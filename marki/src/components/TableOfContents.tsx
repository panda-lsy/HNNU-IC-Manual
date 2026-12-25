import { useEffect, useState } from 'react';
import { PanelRightClose, PanelRightOpen } from 'lucide-react';
import clsx from 'clsx';
import { useAppStore } from '@/store';
import type { Heading } from '@/types';
export const TableOfContents=({headings,onSelect}:{headings:Heading[];onSelect:(anchor:string)=>void})=>{
  const [active,setActive]=useState('');
  const {isTocCollapsed,toggleToc}=useAppStore();
  useEffect(()=>{
    const observer=new IntersectionObserver(entries=>{entries.forEach(e=>{if(e.isIntersecting)setActive(e.target.id);});},{rootMargin:'0px 0px -75% 0px'});
    headings.forEach(h=>{const el=document.getElementById(h.id);if(el)observer.observe(el);});
    return ()=>observer.disconnect();
  },[headings]);
  if(!headings.length)return null;
  return <aside aria-label="本页目录" className={clsx("hidden xl:flex flex-col border-l border-border px-4 py-6 shrink-0 h-full transition-all",isTocCollapsed?"w-14":"w-64")}>
    <div className="flex items-center justify-between mb-4">
      {!isTocCollapsed&&<h2 className="text-sm font-semibold">本页目录</h2>}
      <button onClick={toggleToc} aria-label={isTocCollapsed?'展开本页目录':'折叠本页目录'} className="p-1 rounded hover:bg-surface">{isTocCollapsed?<PanelRightOpen size={18}/>:<PanelRightClose size={18}/>}</button>
    </div>
    {!isTocCollapsed&&<ul className="space-y-1 text-sm overflow-y-auto custom-scrollbar">
      {headings.map(h=><li key={h.id}><button onClick={()=>{setActive(h.id);onSelect(h.id);}} className={clsx("w-full text-left py-1.5 px-2 rounded hover:bg-surface break-words",active===h.id?"text-primary font-medium":"text-gray-500")} style={{paddingLeft:8+Math.max(h.level-2,0)*10}}>{h.text}</button></li>)}
    </ul>}
  </aside>;
};
