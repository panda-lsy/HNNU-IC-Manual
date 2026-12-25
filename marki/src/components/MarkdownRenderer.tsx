import { useEffect, useMemo, useRef } from 'react';
import {sanitizeArticle} from '@/services/sanitize';
import hljs from 'highlight.js/lib/core';
import python from 'highlight.js/lib/languages/python';
import bash from 'highlight.js/lib/languages/bash';
import powershell from 'highlight.js/lib/languages/powershell';
import javascript from 'highlight.js/lib/languages/javascript';
import typescript from 'highlight.js/lib/languages/typescript';
import json from 'highlight.js/lib/languages/json';
import sql from 'highlight.js/lib/languages/sql';
import xml from 'highlight.js/lib/languages/xml';
import yaml from 'highlight.js/lib/languages/yaml';
import cpp from 'highlight.js/lib/languages/cpp';
import java from 'highlight.js/lib/languages/java';
import markdown from 'highlight.js/lib/languages/markdown';
import plaintext from 'highlight.js/lib/languages/plaintext';
import css from 'highlight.js/lib/languages/css';
import dockerfile from 'highlight.js/lib/languages/dockerfile';
for(const [name,language] of Object.entries({python,bash,powershell,javascript,typescript,json,sql,xml,yaml,cpp,java,markdown,plaintext,css,dockerfile})) hljs.registerLanguage(name,language);
hljs.registerAliases(['c'],{languageName:'cpp'});
import 'highlight.js/styles/github-dark.css';

export const MarkdownRenderer=({content,assets,documents}:{content:string;assets:string[];documents:string[]})=>{
  const ref=useRef<HTMLDivElement>(null);
  const sanitized = useMemo(()=>sanitizeArticle(content,assets,documents),[content,assets,documents]);
  useEffect(()=>{
    const body=ref.current;
    if(!body)return;
    const added:HTMLButtonElement[]=[];
    const wrappers:HTMLElement[]=[];
    body.querySelectorAll<HTMLElement>('pre code').forEach(block=>{
      // Language classes originate in escaped Markdown fences. Avoid auto-detection
      // on large examples; browser highlighting remains a visual enhancement.
      const lang=Array.from(block.classList).find(c=>c.startsWith('language-'))?.slice(9);
      if(lang&&hljs.getLanguage(lang)&&!block.dataset.highlighted) hljs.highlightElement(block as HTMLElement);
      const pre=block.parentElement!;
      const wrapper=document.createElement('div');
      wrapper.className='code-wrapper';
      pre.before(wrapper);wrapper.append(pre);wrappers.push(wrapper);
      const copy=document.createElement('button');copy.className='code-copy';copy.type='button';copy.textContent='复制';copy.setAttribute('aria-label','复制代码');
      copy.onclick=async()=>{try{await navigator.clipboard.writeText(block.textContent||'');copy.textContent='已复制';}catch{copy.textContent='请手动复制';}};
      wrapper.append(copy);added.push(copy);
    });
    return ()=>{added.forEach(b=>b.remove());wrappers.forEach(w=>{const pre=w.querySelector('pre');if(pre&&w.parentElement)w.replaceWith(pre);});};
  },[sanitized]);
  return <div ref={ref} className="markdown-body" dangerouslySetInnerHTML={{__html:sanitized}}/>;
};
