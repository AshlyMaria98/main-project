import { useEffect, useRef } from "react";
import "./animations.css";

// Moving glow plus a particle network. "calm" keeps only a faint glow.
function Background({ calm }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    if (calm) return;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const mouse = { x: -999, y: -999 };
    let dots = [];
    let frame;

    const resize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
      const count = Math.min(90, Math.floor((canvas.width * canvas.height) / 18000));
      dots = Array.from({ length: count }, () => ({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        vx: (Math.random() - 0.5) * 0.4,
        vy: (Math.random() - 0.5) * 0.4
      }));
    };

    const line = (a, b, limit, colour) => {
      const distance = Math.hypot(a.x - b.x, a.y - b.y);
      if (distance > limit) return;
      ctx.strokeStyle = `rgba(${colour}, ${0.35 * (1 - distance / limit)})`;
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
    };

    const draw = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      dots.forEach((dot, i) => {
        dot.x += dot.vx;
        dot.y += dot.vy;
        if (dot.x < 0 || dot.x > canvas.width) dot.vx *= -1;
        if (dot.y < 0 || dot.y > canvas.height) dot.vy *= -1;
        ctx.fillStyle = "rgba(96, 165, 250, 0.7)";
        ctx.beginPath();
        ctx.arc(dot.x, dot.y, 1.8, 0, Math.PI * 2);
        ctx.fill();
        for (let j = i + 1; j < dots.length; j++) line(dot, dots[j], 130, "96, 165, 250");
        line(dot, mouse, 180, "34, 211, 238");
      });
      if (!still) frame = requestAnimationFrame(draw);
    };

    const move = (e) => { mouse.x = e.clientX; mouse.y = e.clientY; };
    const onResize = () => { resize(); if (still) draw(); };

    resize();
    draw();
    window.addEventListener("resize", onResize);
    window.addEventListener("mousemove", move);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", onResize);
      window.removeEventListener("mousemove", move);
    };
  }, [calm]);

  return (
    <div className={calm ? "cv-bg cv-calm" : "cv-bg"} aria-hidden="true">
      <div className="cv-glow cv-glow-one" />
      <div className="cv-glow cv-glow-two" />
      {!calm && <canvas ref={canvasRef} />}
    </div>
  );
}

export default Background;
