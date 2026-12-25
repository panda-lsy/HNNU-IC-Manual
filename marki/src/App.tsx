import { useEffect } from 'react';
import { Link, Route, Routes } from 'react-router-dom';
import { MainLayout } from './layouts/MainLayout';
import { HomePage } from './pages/HomePage';
import { DocPage } from './pages/DocPage';
import { useAppStore } from './store';
function App() {
  const theme = useAppStore(s=>s.theme);
  useEffect(() => { document.documentElement.classList.toggle('dark',theme==='dark'); }, [theme]);
  return <Routes><Route path="/" element={<MainLayout/>}>
    <Route index element={<HomePage/>}/>
    <Route path="view/*" element={<DocPage/>}/>
    <Route path="*" element={<div className="p-8"><h1 className="font-bold text-2xl">没有找到该页面</h1><Link to="/">返回手册首页</Link></div>}/>
  </Route></Routes>;
}
export default App;
