
import "../App.css";

function Home({ onStart }) {
  return (
    <div className="home">

      <nav className="navbar">
        <h2 className="logo">C Visualizer</h2>

        <div className="nav-links">
          <a href="#">Home</a>
          <a href="#">Program Library</a>
          <a href="#">About</a>
        </div>
      </nav>

      <section className="hero">
        <div className="hero-text">
          <h1>Understand C Programming Visually</h1>

          <p>
            Learn how C programs execute, step by step.
            Watch code come to life through visualizations
            and narration.
          </p>

        <button onClick={onStart}>Start Visualizing</button>
        </div>

        <div className="code-card">
          <div className="code-header">sample.c</div>
          <pre>
{`#include <stdio.h>

int main() {
    int a = 10;
    int b = 20;
    int sum = a + b;

    printf("%d", sum);

    return 0;
}`}
          </pre>
        </div>
      </section>

      <section className="features">
        <h2>Learn Programming Step by Step</h2>

        <div className="feature-cards">
          <div className="feature-card">
            <h3>Code Execution</h3>
            <p>Understand how each line of C code executes.</p>
          </div>

          <div className="feature-card">
            <h3>Visual Animation</h3>
            <p>See variables and program flow through animation.</p>
          </div>

          <div className="feature-card">
            <h3>Audio Narration</h3>
            <p>Listen to explanations while watching the video.</p>
          </div>
        </div>
      </section>

    </div>
  );
}

export default Home;
