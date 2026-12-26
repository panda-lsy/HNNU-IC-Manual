import { useEffect, useState, useRef } from 'react';
import { useLocation, useNavigate, Link } from 'react-router-dom';
import { loadDocument, getNavigation, documentRoute } from '@/services/docs';
import type {DocContent,NavItem} from '@/types';
import {MarkdownRenderer} from '../components/MarkdownRenderer';
import {TableOfContents} from '../components/TableOfContents';
import {ChevronLeft,ChevronRight,Loader2} from 'lucide-react';
import {useScrollClass} from '@/hooks/useScrollClass';
function flatten(items:NavItem[]):NavItem[]{return items.flatMap(i=>[...(i.path?[i]:[]),...flatten(i.children||[])]);}
export const DocPage=()=>{
  const location=useLocation(), navigate=useNavigate();
  let path='';
  try{path=decodeURIComponent(location.pathname.replace(/^\/view/,''));}catch{path='';}
  const anchor=new URLSearchParams(location.search).get('anchor');
  const [doc,setDoc]=useState<DocContent|null>(null);
  const [loadedPath,setLoadedPath]=useState<string|null>(null); const loading=loadedPath!==path;
  const [failed,setFailed]=useState(false);
  const [previous,setPrevious]=useState<NavItem|null>(null), [next,setNext]=useState<NavItem|null>(null);
  const scroller=useRef<HTMLDivElement>(null);
  useScrollClass(scroller);
  useEffect(()=>{
    let active=true;

    Promise.all([loadDocument(path),getNavigation()]).then(([result,all])=>{
      if(!active)return;
      setDoc(result);
      const flat=flatten(all), idx=result?flat.findIndex(i=>i.path===result.path):-1;
      setPrevious(idx>0?flat[idx-1]:null);setNext(idx>=0&&idx+1<flat.length?flat[idx+1]:null);
      setFailed(false);setLoadedPath(path);
    }).catch(()=>{if(active){setDoc(null);setFailed(true);setLoadedPath(path);}});
    return ()=>{active=false;};
  },[path]);
  useEffect(()=>{
    if(!doc||loading)return;
    document.title=doc.metadata.title+' · HNNU-Wiki';
    const frame=requestAnimationFrame(()=>{
      if(anchor){document.getElementById(anchor)?.scrollIntoView({block:'start'});}
      else scroller.current?.scrollTo({top:0});
    });
    return ()=>cancelAnimationFrame(frame);
  },[doc,anchor,loading]);
  const jump=(id:string)=>{
    if(doc){navigate(documentRoute(doc.path,id));document.getElementById(id)?.scrollIntoView({block:'start',behavior:'smooth'});}
  };
  if(loading)return <div className="flex flex-1 items-center justify-center gap-3 text-gray-500"><Loader2 className="animate-spin"/>正在加载…</div>;
  if(!doc)return <div className="p-10"><h1 className="text-2xl font-bold">{failed?'暂时无法加载手册':'没有找到该文档'}</h1><Link to="/" className="text-primary mt-4 block">返回首页</Link><a href="/classic.html" className="text-primary mt-4 block">查看经典版</a></div>;
  return <div className="flex w-full h-full overflow-hidden">
    <div ref={scroller} className="flex-1 min-w-0 overflow-y-auto h-full custom-scrollbar px-4 md:px-8 py-6">
      <article className="mx-auto max-w-4xl w-full min-w-0">
        <div className="text-sm text-gray-500 mb-1 break-all">{doc.path.slice(1)}</div>
        <div className="flex items-center justify-between gap-2 text-sm text-gray-500 mb-3">
          {doc.metadata.lastModified?<span>版本更新：{new Date(doc.metadata.lastModified).toLocaleDateString('zh-CN')}</span>:<span>HNNU-Wiki · 学生互助</span>}
          <a href={doc.classic} className="text-primary shrink-0">经典版</a>
        </div>
        {!!doc.headings.length&&<details className="xl:hidden mb-4 p-3 rounded-lg border border-border">
          <summary className="font-medium text-sm cursor-pointer">本页目录</summary>
          <ul className="pt-1 space-y-1">{doc.headings.map(h=><li key={h.id}><button className="text-sm text-primary text-left" onClick={()=>jump(h.id)}>{h.text}</button></li>)}</ul>
        </details>}
        <MarkdownRenderer content={doc.content} assets={doc.allowedAssets||[]} documents={doc.allowedDocuments||[]}/>
        {(previous||next)&&<div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-10 mb-7">
          {previous&&<Link className="rounded-lg border border-border p-3 hover:bg-surface" to={documentRoute(previous.path)}><span className="flex items-center gap-1 text-xs text-gray-500"><ChevronLeft size={15}/>上一页</span><strong>{previous.title}</strong></Link>}
          {next&&<Link className="rounded-lg border border-border p-3 hover:bg-surface" to={documentRoute(next.path)}><span className="flex items-center gap-1 text-xs text-gray-500">下一页<ChevronRight size={15}/></span><strong>{next.title}</strong></Link>}
        </div>}
        <footer className="mt-10 pt-5 border-t border-border text-sm text-gray-500">海师学生社区共建的开放学习手册。<a className="text-primary" href="/LICENSE.txt">内容许可</a> · <a className="text-primary" href="/marki-license.txt">Marki 许可和来源</a></footer>
      </article>
    </div>
    <TableOfContents headings={doc.headings} onSelect={jump}/>
  </div>;
};
