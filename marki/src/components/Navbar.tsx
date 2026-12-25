import { useEffect, useState } from 'react';
import { Menu, Moon, Sun, Search, X, Github } from 'lucide-react';
import { useAppStore } from '@/store';
import { searchDocs, documentRoute } from '@/services/docs';
import { Link, useNavigate } from 'react-router-dom';
import type {SearchResult} from '@/types';
export const Navbar = () => {
  const {toggleSidebar,theme,toggleTheme} = useAppStore();
  const [query,setQuery] = useState('');
  const [open,setOpen] = useState(false);
  const [results,setResults] = useState<SearchResult[]>([]);
  const [error,setError] = useState(false);
  const navigate = useNavigate();
  useEffect(()=>{
    let active = true;
    const timer = setTimeout(()=>{
      if(!query.trim()) {setResults([]);return;}
      searchDocs(query).then(found=>{if(active){setResults(found);setError(false);}}).catch(()=>{if(active){setResults([]);setError(true);}});
    },200);
    return ()=>{active=false;clearTimeout(timer);};
  },[query]);
  const select = (item:SearchResult) => {navigate(documentRoute(item.path));setQuery('');setOpen(false);}
  return <header className="sticky top-0 z-40 w-full border-b border-border bg-background/95">
    <div className="flex w-full h-14 items-center gap-2 px-3 md:px-5">
      <button className="p-2 rounded-md hover:bg-surface md:hidden" onClick={toggleSidebar} aria-label="打开目录"><Menu size={21}/></button>
      <Link to="/" className="shrink-0 flex items-center gap-3 mr-4 font-bold text-xl">
        <span className="brand-logo">HN</span><span className="hidden md:inline">HNNU-Wiki</span>
      </Link>
      <div className="flex-1 min-w-0 flex items-center md:justify-end">
        <div className="relative w-full md:w-80">
          <Search className="absolute top-2.5 left-2.5 text-gray-500" size={17}/>
          <input value={query} onChange={e=>{setQuery(e.target.value);setOpen(true);}} onFocus={()=>setOpen(true)}
            onKeyDown={e=>{if(e.key==='Escape')setOpen(false);if(e.key==='Enter'&&results[0])select(results[0]);}}
            className="w-full h-9 rounded-md border border-border bg-surface px-8 text-sm outline-none focus:ring-2 focus:ring-primary"
            aria-label="全文搜索" type="search" placeholder="搜索手册…" />
          {query && <button className="absolute right-2 top-2.5" onClick={()=>{setQuery('');setOpen(false);}} aria-label="清空搜索"><X size={16}/></button>}
          {open&&query.trim()&&<div className="marki-search-results absolute top-full mt-2 right-0 z-50 w-full md:w-96 rounded-lg border border-border shadow-lg bg-background max-h-96 overflow-y-auto" role="region" aria-label="搜索结果">
            {results.length ? results.map(r=><button key={r.path} className="block text-left w-full p-3 border-b border-border hover:bg-surface" onClick={()=>select(r)}>
              <strong className="text-primary text-sm">{r.title}</strong><div className="text-xs text-gray-500 line-clamp-2 mt-1">{r.snippet}</div>
            </button>) : <div className="p-3 text-sm text-gray-500">{error?'暂时无法搜索':'未找到结果'}</div>}
          </div>}
        </div>
      </div>
      <a className="hidden lg:block px-2 text-sm text-gray-500 hover:text-primary" href="/classic.html">经典版</a>
      <a className="p-2 rounded hover:bg-surface" href="https://github.com/panda-lsy/HNNU-IC-Manual" target="_blank" rel="noopener noreferrer" aria-label="GitHub仓库"><Github size={21}/></a>
      <button className="p-2 rounded hover:bg-surface" onClick={toggleTheme} aria-label="切换深浅色">{theme==='dark'?<Sun size={21}/>:<Moon size={21}/>}</button>
    </div>
  </header>;
};
