
import Editor from "@monaco-editor/react";
import { useState, useEffect, useRef } from "react";
import "../App.css";
import "./CodeEditor.css";

// Zone 1 backend (run "python3 app.py" first)
const API_URL = "http://127.0.0.1:5000/api/trace";

// Turns a value from the trace into text. Long arrays are shortened.
function formatValue(value) {
  if (!Array.isArray(value)) return String(value);
  const shown = value.slice(0, 20).map(formatValue).join(", ");
  return `[${shown}${value.length > 20 ? ", ..." : ""}]`;
}

// Turns the Zone 1 trace into the shape this page displays
function toSteps(trace) {
  return trace.steps.map((s) => ({
    line: s.line,
    description: `${s.function}(): about to run  ${(trace.program.source_lines[s.line - 1] || "").trim()}`,
    variables: Object.fromEntries(
      Object.entries(s.variables).map(([name, v]) => [name, formatValue(v.value)])
    ),
    output: s.stdout_so_far,
    raw: s.variables
  }));
}

// Tells the student what kind of value the waiting line expects
function inputHint(line = "") {
  const kinds = {
    d: "a whole number, like 5 (no letters or decimals)",
    i: "a whole number, like 5 (no letters or decimals)",
    f: "a number, like 12.5",
    c: "one character, like A",
    s: "one word without spaces"
  };
  if (line.includes("fgets")) return "a line of text";
  const found = [...line.matchAll(/%l*([difcs])/g)].map((m) => m[1]);
  if (!line.includes("scanf") || found.length === 0) return "a value";
  if (found.length === 1) return kinds[found[0]];
  return `${found.length} values separated by spaces, each ${kinds[found[0]]}`;
}

function CodeEditor({ selectedProgram, onBack }) {

const defaultCode = `#include <stdio.h>

int main() {
    int a = 10;
    int b = 20;
    int sum = a + b;

    printf("%d", sum);

    return 0;
}`;

const [code, setCode] = useState(
    selectedProgram?.code || defaultCode
);
  const [input, setInput] = useState("");
  const [currentStep, setCurrentStep] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [started, setStarted] = useState(false);
  const [steps, setSteps] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [waiting, setWaiting] = useState(false); // program is asking for input
  const [answer, setAnswer] = useState("");      // what the student is typing
  const [hint, setHint] = useState("");          // what kind of value to type

  const step = steps[currentStep];
  const lastStep = steps.length - 1;

  const editorRef = useRef(null);
  const marks = useRef(null);
  const [ready, setReady] = useState(false);

  // Highlight the current line inside the editor
  useEffect(() => {
    const editor = editorRef.current;
    if (!editor) return;
    marks.current?.clear();
    if (!step) return;
    marks.current = editor.createDecorationsCollection([{
      range: { startLineNumber: step.line, startColumn: 1, endLineNumber: step.line, endColumn: 1 },
      options: { isWholeLine: true, className: "cv-line" }
    }]);
    editor.revealLineInCenterIfOutsideViewport(step.line);
  }, [step, ready]);

  // Automatically move to the next step during playback
  useEffect(() => {
    if (!isPlaying) return;

    if (currentStep >= lastStep) {
      setIsPlaying(false);
      return;
    }

    const timer = setTimeout(() => {
      setCurrentStep((previous) => previous + 1);
    }, 1500);

    return () => clearTimeout(timer);
  }, [isPlaying, currentStep, lastStep]);

  // Runs the program with the input given so far and shows the step "startAt"
  const runProgram = async (typed, startAt, keepPlaying) => {
    setIsPlaying(false);
    setError("");
    setLoading(true);

    try {
      const response = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code, input: typed, name: selectedProgram?.name })
      });
      const trace = await response.json();

      if (!response.ok) {
        setError(trace.error || "The server could not run this program.");
        return false;
      }

      const { status, message } = trace.termination;
      if (status === "bad_input") {
        setError(`Wrong input. Please enter ${hint}.`);
        return false;
      }
      if (status !== "normal" && status !== "needs_input") {
        setError(`${status}: ${message}`);
      }

      const newSteps = toSteps(trace);
      setSteps(newSteps);
      setInput(typed);
      setWaiting(status === "needs_input");
      setStarted(newSteps.length > 0);
      const end = Math.max(0, newSteps.length - 1);
      if (status === "needs_input") {
        // go straight to the line that is waiting, and hold there
        const waitingLine = newSteps[end]?.line;
        setHint(inputHint(trace.program.source_lines[waitingLine - 1]));
        setCurrentStep(end);
        setIsPlaying(false);
      } else {
        setCurrentStep(Math.min(startAt, end));
        setIsPlaying(keepPlaying);
      }
      return true;
    } catch {
      setError("Could not reach the backend. Is app.py running?");
      return false;
    } finally {
      setLoading(false);
    }
  };

  const clearRun = () => {
    setIsPlaying(false);
    setStarted(false);
    setSteps([]);
    setCurrentStep(0);
    setInput("");
    setAnswer("");
    setWaiting(false);
    setError("");
  };

  const handleRun = () => {
    clearRun();
    runProgram("", 0, false);
  };

  // Adds the typed value and continues from the line that was waiting
  const handleInput = async () => {
    if (!answer.trim() || loading) return;
    if (await runProgram(input + answer + "\n", currentStep, false)) {
      setAnswer("");
    }
  };

  // True when the execution has reached the line that needs input
  const askNow = started && waiting && currentStep === lastStep;

  const handleBackward = () => {
    setIsPlaying(false);
    setCurrentStep((previous) => Math.max(0, previous - 1));
  };

  const handleForward = () => {
    setIsPlaying(false);
    setCurrentStep((previous) => Math.min(lastStep, previous + 1));
  };

  const handlePlayPause = () => {
    if (currentStep >= lastStep) {
      setCurrentStep(0);
      setIsPlaying(true);
    } else {
      setIsPlaying((previous) => !previous);
    }
  };

  const handleReset = () => {
    setIsPlaying(false);
    setCurrentStep(0);
  };

  return (
<div className="workspace cv">
  <header className="workspace-header">
    <button onClick={onBack}>← Back</button>
    <h2>C Visualizer</h2>
    <span>Program Workspace</span>
  </header>
      <h1>{selectedProgram?.name || "Your Own Program"}</h1>
      <p>Write your C program and understand its execution visually.</p>

      <div className="workspace-panels">

        <section className="editor-panel">
          <h3>Code Editor</h3>

          <div className="editor-toolbar">
            <span>main.c</span>
            <span>C Language</span>
          </div>

          <Editor
            height="340px"
            language="c"
            theme="vs-dark"
            onMount={(editor) => { editorRef.current = editor; setReady(true); }}
            value={code}
            onChange={(value) => { setCode(value || ""); clearRun(); }}
            options={{
              minimap: { enabled: false },
              fontSize: 15,
              lineNumbers: "on",
              automaticLayout: true,
              tabSize: 4,
              scrollBeyondLastLine: false,
              wordWrap: "on",
            }}
          />
        </section>

        <section className="visualization-panel">
          <h3>Execution Visualization</h3>

          {error && <p style={{ whiteSpace: "pre-wrap" }}>{error}</p>}

          {!started ? (
            <div className="visualization-empty">
              <span>▶</span>
              <h4>Ready to Visualize</h4>
              <p>
                Click Run & Visualize to see the
                execution steps and variable values.
              </p>
            </div>
          ) : (
            <div className="execution-content">
              <h4>Execution Step {currentStep + 1} / {steps.length}</h4>

              <p className="execution-description">
                {step.description}
              </p>

              <p className="execution-line">
                Current Line: {step.line}
              </p>

              {askNow && (
                <div>
                  <h4>⌨ The program is waiting for your input</h4>
                  <p>{step.output.trimEnd().split("\n").pop() || `Line ${step.line} needs a value`}</p>
                  <p>Enter {hint}</p>
                  <input
                    autoFocus
                    value={answer}
                    onChange={(e) => setAnswer(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && handleInput()}
                    placeholder="Type here and press Enter"
                  />
                  <button onClick={handleInput} disabled={loading}>Submit</button>
                </div>
              )}

              <h4>Variable Values</h4>

              {Object.keys(step.variables).length === 0 ? (
                <p>No variables initialized yet.</p>
              ) : (
                <div className="variable-list">
                  {Object.entries(step.variables).map(([name, value]) => {
                    const before = steps[currentStep - 1]?.variables[name];
                    const list = step.raw[name].value;
                    const changed = before !== undefined && before !== value;
                    return (
                      <div className={changed ? "variable-row cv-changed" : "variable-row"} key={name}>
                        <span>{name}</span>
                        {Array.isArray(list) && !Array.isArray(list[0]) ? (
                          <div className="cv-array">
                            {list.slice(0, 20).map((item, i) => (
                              <div key={i}><strong>{item}</strong><small>{i}</small></div>
                            ))}
                          </div>
                        ) : (
                          <strong>{value}</strong>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}

              <h4>Program Output</h4>
              <div className="program-output" style={{ whiteSpace: "pre-wrap" }}>
                {step.output || "No output yet"}
              </div>
            </div>
          )}
        </section>

      </div>

      <div className="workspace-actions">
        <button onClick={handleRun} disabled={loading}>
          {loading ? "Running..." : "Run & Visualize"}
        </button>
        <span>Live execution mode</span>
      </div>

      <section className="execution-controls">
        <h3>Execution Controls</h3>

        <div className="control-buttons">
          <button
            onClick={handleBackward}
            disabled={!started || waiting || currentStep === 0}
          >
            ◀ Step Backward
          </button>

          <button
            onClick={handleForward}
            disabled={!started || waiting || currentStep === lastStep}
          >
            ▶ Step Forward
          </button>

          <button
            onClick={handlePlayPause}
            disabled={!started || waiting}
          >
            {isPlaying ? "⏸ Pause" : "▶ Play"}
          </button>

          <button
            onClick={handleReset}
            disabled={!started || waiting}
          >
            ↻ Reset
          </button>
        </div>
      </section>

    </div>
  );
}

export default CodeEditor;
