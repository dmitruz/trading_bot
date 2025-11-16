// src/App.js
import React, { useEffect, useState } from "react";
import { io } from "socket.io-client";
import "./App.css";

const socket = io("http://localhost:8000");

function App() {
  const [logs, setLogs] = useState([]);
  const [state, setState] = useState({});
  const [trading, setTrading] = useState(false);

  useEffect(() => {
    socket.on("message", (payload) => {
      if (payload.type === "log" || payload.type === "summary") {
        setLogs((prev) => [...prev, payload]);
      }
      if (payload.type === "state") {
        setState(payload);
        setTrading(payload.running);
      }
    });

    return () => socket.off("message");
  }, []);

 const startTrading = async () => {
  try {
    const res = await fetch("http://localhost:8000/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rounds: 2, interval_sec: 10 }), // must be JSON
    });
    const data = await res.json();
    console.log("Start response:", data);
  } catch (err) {
    console.error("Failed to start trading:", err);
  }
};

const stopTrading = async () => {
  try {
    const res = await fetch("http://localhost:8000/stop", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    });
    const data = await res.json();
    console.log("Stop response:", data);
  } catch (err) {
    console.error("Failed to stop trading:", err);
  }
};


  return (
    <div className="app">
      <h1>Trading Bot</h1>
      <div className="buttons">
        <button onClick={startTrading} disabled={trading}>Start Trading</button>
        <button onClick={stopTrading} disabled={!trading}>Stop Trading</button>
      </div>
      <div className="summary">
        <p>Balance: £{state.balance || 0}</p>
        <p>Total Profit: £{state.profit || 0}</p>
      </div>
      <div className="logs">
        {logs.map((log, index) => (
          <div key={index} className={log.type === "summary" ? "summary-log" : "log"}>
            {log.type === "summary"
              ? `Cycle ${log.cycle}: BUY ${log.price_buy}, SELL ${log.price_sell}, Profit ${log.trade_profit}`
              : log.msg}
          </div>
        ))}
      </div>
    </div>
  );
}

export default App;

