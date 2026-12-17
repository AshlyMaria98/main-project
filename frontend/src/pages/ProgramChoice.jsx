
import "../App.css";

function ProgramChoice({ onHome, onWriteCode, onExplorePrograms }) {
  return (
    <div className="choose-page">

      <button onClick={onHome}>
        ← Return to Home
      </button>

      <h1>Choose Your Program</h1>

      <p>
        Start learning how C programs execute step by step.
      </p>

      <div className="choice-container">

        <div className="choice-card">
          <h2>Try Your Own Code</h2>

          <p>
            Write or paste your own C program
            and visualize its execution.
          </p>

          <button onClick={onWriteCode}>
            Write C Program
          </button>
        </div>

        <div className="choice-card">
          <h2>Existing Programs</h2>

          <p>
            Choose from our collection of C
            programs and understand how they work.
          </p>
<button onClick={onExplorePrograms}>
  Explore Programs
</button>
        </div>

      </div>
    </div>
  );
}
export default ProgramChoice;
