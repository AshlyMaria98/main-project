
import Editor from "@monaco-editor/react";
import { useState, useEffect } from "react";
import "../App.css";

const sampleSteps = [
  {
    line: 3,
    description: "Program starts. We enter the main() function.",
    variables: {}
  },
  {
    line: 4,
    description: "Variable a is declared and assigned the value 10.",
    variables: { a: 10 }
  },
  {
    line: 5,
    description: "Variable b is declared and assigned the value 20.",
    variables: { a: 10, b: 20 }
  },
  {
    line: 6,
    description: "The values of a and b are added. sum becomes 30.",
    variables: { a: 10, b: 20, sum: 30 }
  },
  {
    line: 8,
    description: "The result 30 is printed on the screen.",
    variables: { a: 10, b: 20, sum: 30 },
    output: "30"
  },
  {
    line: 10,
    description: "The program finishes successfully.",
    variables: { a: 10, b: 20, sum: 30 },
    output: "30"
  }
];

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

  const step = sampleSteps[currentStep];
  const lastStep = sampleSteps.length - 1;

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

  const handleRun = () => {
    setCurrentStep(0);
    setIsPlaying(false);
    setStarted(true);
  };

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
<div className="workspace">
  <header className="workspace-header">
    <button onClick={onBack}>← Back</button>
    <h2>C Visualizer</h2>
    <span>Program Workspace</span>
  </header>
      <h1>Code Execution Workspace</h1>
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
            value={code}
            onChange={(value) => setCode(value || "")}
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

          {!started ? (
            <div className="visualization-empty">
              <span>▶</span>
              <h4>Ready to Visualize</h4>
              <p>
                Click Run & Visualize to see sample
                execution steps and variable values.
              </p>
            </div>
          ) : (
            <div className="execution-content">
              <h4>Execution Step {currentStep + 1} / {sampleSteps.length}</h4>

              <p className="execution-description">
                {step.description}
              </p>

              <p className="execution-line">
                Current Line: {step.line}
              </p>

              <h4>Variable Values</h4>

              {Object.keys(step.variables).length === 0 ? (
                <p>No variables initialized yet.</p>
              ) : (
                <div className="variable-list">
                  {Object.entries(step.variables).map(([name, value]) => (
                    <div className="variable-row" key={name}>
                      <span>{name}</span>
                      <strong>{value}</strong>
                    </div>
                  ))}
                </div>
              )}

              <h4>Program Output</h4>
              <div className="program-output">
                {step.output || "No output yet"}
              </div>
            </div>
          )}
        </section>

      </div>

      <section className="input-panel">
        <h3>Program Input</h3>
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Enter input if your program requires it..."
        />
      </section>

      <div className="workspace-actions">
        <button onClick={handleRun}>Run & Visualize</button>
        <span>Sample execution mode</span>
      </div>

      <section className="execution-controls">
        <h3>Execution Controls</h3>

        <div className="control-buttons">
          <button
            onClick={handleBackward}
            disabled={!started || currentStep === 0}
          >
            ◀ Step Backward
          </button>

          <button
            onClick={handleForward}
            disabled={!started || currentStep === lastStep}
          >
            ▶ Step Forward
          </button>

          <button
            onClick={handlePlayPause}
            disabled={!started}
          >
            {isPlaying ? "⏸ Pause" : "▶ Play"}
          </button>

          <button
            onClick={handleReset}
            disabled={!started}
          >
            ↻ Reset
          </button>
        </div>
      </section>

    </div>
  );
}

export default CodeEditor;
