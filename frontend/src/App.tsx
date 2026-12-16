import { Dashboard } from "./pages/Dashboard";

export default function App() {
  return (
    <main className="app">
      <header className="app-header">
        <h1>股票概念辅助系统</h1>
        <p>行情观察 · 概念追踪 · 辅助决策（仅供研究参考，不构成投资建议）</p>
      </header>
      <Dashboard />
    </main>
  );
}
