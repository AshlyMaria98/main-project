import { useState } from "react";

import Home from "./pages/Home";
import ProgramChoice from "./pages/ProgramChoice";
import CodeEditor from "./pages/CodeEditor";
import ProgramsLibrary from "./pages/ProgramsLibrary";
import Background from "./components/Background";
import ThemeToggle from "./components/ThemeToggle";

function App() {
  const [page, setPage] = useState("home");
  const [selectedProgram, setSelectedProgram] = useState(null);

  return (
    <div>
      <Background calm={page === "editor"} />
      <ThemeToggle />

      {page === "home" && (
        <Home onStart={() => setPage("choose")} />
      )}

      {page === "choose" && (
        <ProgramChoice
          onHome={() => setPage("home")}
          onWriteCode={() => {
            setSelectedProgram(null);
            setPage("editor");
          }}
          onExplorePrograms={() => setPage("library")}
        />
      )}

      {page === "library" && (
        <ProgramsLibrary
          onBack={() => setPage("choose")}
          onSelectProgram={(program) => {
            setSelectedProgram(program);
            setPage("editor");
          }}
        />
      )}

      {page === "editor" && (
        <CodeEditor
          selectedProgram={selectedProgram}
          onBack={() => {
            setPage(selectedProgram ? "library" : "choose");
          }}
        />
      )}
    </div>
  );
}

export default App;
