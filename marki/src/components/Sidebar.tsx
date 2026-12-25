import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { ChevronDown, ChevronRight } from 'lucide-react';
import type { NavItem } from '../types';
import { useAppStore } from '../store';
import { documentRoute } from '../services/docs';
import clsx from 'clsx';
function routeMatches(path:string, target:string):boolean {
  try { return decodeURIComponent(path) === decodeURIComponent(documentRoute(target)); } catch {return false;}
}
function contains(item:NavItem,path:string):boolean {
  return Boolean(item.path&&routeMatches(path,item.path)) || Boolean(item.children?.some(i=>contains(i,path)));
}
const SidebarItem=({item,level=0}:{item:NavItem;level?:number})=>{
  const loc=useLocation();
  const [expanded,setExpanded]=useState<boolean|null>(null);
  const active=contains(item,loc.pathname);
  const close=useAppStore(s=>s.closeSidebar);
  const opened=expanded??active;
  if(item.children?.length) return <div className="mb-1">
    <button aria-expanded={opened} onClick={()=>setExpanded(!opened)} style={{paddingLeft:12+level*12}}
      className="flex items-center w-full py-2 pr-2 rounded-md hover:bg-surface text-left font-medium text-sm">
      <span className="flex-1">{item.title}</span>{opened?<ChevronDown size={16}/>:<ChevronRight size={16}/>}
    </button>
    {opened && <div className="pl-1">{item.children.map((child,i)=><SidebarItem item={child} level={level+1} key={child.path||child.title+i}/>)}</div>}
  </div>;
  if(!item.path)return null;
  return <Link className={clsx("block w-full text-sm rounded-md mr-1 py-1.5 pr-2 hover:bg-surface break-words",active?"text-primary bg-surface font-semibold":"text-gray-600 dark:text-gray-400")}
    aria-current={active?'page':undefined} style={{paddingLeft:12+level*12}}
    to={documentRoute(item.path)} onClick={close}>{item.title}</Link>;
};
export const Sidebar=({items}:{items:NavItem[]})=><nav aria-label="手册导航" className="space-y-2">
  {items.map((item,i)=><section key={item.title+i} className="mb-5">
    {!item.path&&item.children?.length?<><h3 className="mx-2 px-3 py-1.5 mb-2 rounded-md font-bold text-center text-sm text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-gray-800">{item.title}</h3>
      {item.children.map((child,n)=><SidebarItem item={child} key={child.path||child.title+n}/>)}</>:<SidebarItem item={item}/>}
  </section>)}
</nav>;
