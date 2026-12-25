import DOMPurify from 'dompurify';
// First gate: the build-time Markdown renderer rejects raw HTML and links to
// non-public artifacts. Second gate: browser HTML sanitization and exact published
// asset/route allowlists. Unrecognized links/images fail closed.
export function sanitizeArticle(html:string, assets:string[], documents:string[]):string {
  const clean = DOMPurify.sanitize(html, {
    ALLOWED_TAGS: ['h1','h2','h3','h4','h5','h6','p','a','img','pre','code','ul','ol','li','table','thead','tbody','tr','th','td','blockquote','strong','em','s','del','br','hr','span','div','kbd','sub','sup'],
    ALLOWED_ATTR:['id','href','src','alt','title','class','loading','decoding','rel','start','colspan','rowspan'],
    ALLOWED_URI_REGEXP:/^(?:https?:\/\/[^\s]+|\/(?!\/)[^\s]*|#[^\s]*)$/i,
    ALLOW_DATA_ATTR:false,ALLOW_ARIA_ATTR:false,
  });
  const assetSet=new Set(assets);
  const docSet=new Set(documents);
  const fragment = document.createElement('template');
  fragment.innerHTML = clean;
  fragment.content.querySelectorAll('a[href]').forEach(a=>{
    const href=a.getAttribute('href')||'';
    if(/^https?:\/\//i.test(href)){
      try{const url=new URL(href);if(url.username||url.password)throw Error('credentials');a.setAttribute('target','_blank');a.setAttribute('rel','noopener noreferrer');}
      catch{a.removeAttribute('href');}
    } else if(href.startsWith('/#/view/')){
      try {
        const path=decodeURIComponent(href.slice('/#/view'.length).split('?')[0]);
        if(!docSet.has(path))a.removeAttribute('href');
      } catch{a.removeAttribute('href');}
    } else if(!assetSet.has(href))a.removeAttribute('href');
  });
  fragment.content.querySelectorAll('img[src]').forEach(img=>{
    const src=img.getAttribute('src')||'';
    if(!assetSet.has(src)||!/^\/assets\/(?:wiki|legacy)\//.test(src)) img.removeAttribute('src');
  });
  return fragment.innerHTML;
}