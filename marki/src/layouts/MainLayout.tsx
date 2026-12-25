import { useState, useEffect, useRef } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { Navbar } from '@/components/Navbar';
import { Sidebar } from '@/components/Sidebar';
import { useAppStore } from '@/store';
import { getNavigation } from '@/services/docs';
import { useScrollClass } from '@/hooks/useScrollClass';
import clsx from 'clsx';
import { X } from 'lucide-react';
import type { NavItem } from '@/types';
export const MainLayout=()=>{
  const {isSidebarOpen,closeSidebar,theme}=useAppStore();
  const location=useLocation();
  const [navItems,setNavItems]=useState<NavItem[]>([]);
  const [error,setError]=useState(false);
  const aside=useRef<HTMLDivElement>(null);useScrollClass(aside);
  useEffect(()=>{let active=true;getNavigation().then(n=>{if(active)setNavItems(n)}).catch(()=>{if(active)setError(true)});return()=>{active=false};},[]);
  useEffect(()=>{closeSidebar();},[location.pathname,closeSidebar]);
  const sidebarContent=error?<div className="text-sm p-3">目录暂时不可用。<a href="/classic.html">经典版</a></div>:<Sidebar items={navItems}/>;
  const credit=<div className="p-3 border-t border-border text-xs text-gray-500"><a href="https://github.com/Limnov/Marki" target="_blank" rel="noopener noreferrer">Powered by Marki</a> · <a href="/marki-license.txt">MIT</a> · <a href="/classic.html">经典版</a></div>;
  return <div className={clsx("h-screen bg-background text-text flex flex-col overflow-hidden",theme)}>
    <Navbar/>
    <div className="flex flex-1 min-h-0 w-full overflow-hidden">
      <aside className="hidden md:flex flex-col w-64 xl:w-72 shrink-0 border-r border-border h-full bg-background">
        <div ref={aside} className="flex-1 min-h-0 overflow-y-auto py-6 px-2 custom-scrollbar">{sidebarContent}</div>{credit}
      </aside>
      {isSidebarOpen&&<div className="fixed inset-0 z-50 md:hidden flex" role="dialog" aria-label="移动端文档目录">
        <button className="fixed inset-0 bg-black/50" onClick={closeSidebar} aria-label="关闭目录背景"/>
        <div className="relative w-4/5 max-w-sm bg-background h-full shadow-xl flex flex-col">
          <div className="flex items-center justify-between p-4 border-b border-border"><span className="font-bold">手册目录</span><button onClick={closeSidebar} aria-label="关闭目录"><X/></button></div>
          <div className="flex-1 min-h-0 overflow-y-auto p-3">{sidebarContent}</div>{credit}
        </div>
      </div>}
      <main className="flex-1 min-w-0 overflow-hidden flex flex-col h-full"><Outlet/></main>
    </div>
  </div>;
};
