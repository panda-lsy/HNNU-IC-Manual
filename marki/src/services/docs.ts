import type { DocContent, NavItem, SearchEntry, SearchResult } from '../types';
type Index = { navigation: NavItem[]; documents: Record<string, string>; aliases?: Record<string,string>; search: SearchEntry[]; revision: string; assets: string[] };
let cached: Promise<Index> | undefined;
export function loadIndex(): Promise<Index> {
  return cached ||= fetch('/marki-data/index.json', { credentials: 'omit' }).then(async r => {
    if (!r.ok) throw new Error('文档索引不可用');
    return await r.json() as Index;
  }).catch(error => { cached = undefined; throw error; });
}
export const encodeDocPath = (path: string) => path.split('/').map(encodeURIComponent).join('/');
export const documentRoute = (path: string, anchor?: string) =>
  '/view' + encodeDocPath(path) + (anchor ? '?anchor=' + encodeURIComponent(anchor) : '');
export const getNavigation = async (): Promise<NavItem[]> => (await loadIndex()).navigation;
export async function loadDocument(path: string): Promise<DocContent | null> {
  const index = await loadIndex();
  const normalized = path.startsWith('/') ? path : '/' + path;
  // A path is never interpolated into a request: only index-approved, fixed-length identifiers.
  const lookup = (p:string):string => {
    if(Object.hasOwn(index.documents,p)) return p;
    const target = index.aliases && Object.hasOwn(index.aliases,p) ? index.aliases[p] : '';
    return target && Object.hasOwn(index.documents,target) ? target : '';
  };
  const key = lookup(normalized) || (!normalized.endsWith('.md') ? lookup(normalized + '.md') : '');
  const id = key && index.documents[key];
  if (!id || !/^[a-f0-9]{64}$/.test(id)) return null;
  const r = await fetch('/marki-data/documents/' + id + '.json', { credentials: 'omit' });
  if (!r.ok) return null;
  const data = await r.json() as DocContent;
  return data.path === key ? {...data,allowedAssets:index.assets,allowedDocuments:Object.keys(index.documents)} : null;
}
export async function searchDocs(query: string): Promise<SearchResult[]> {
  const terms = query.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
  if (!terms.length) return [];
  const {search} = await loadIndex();
  return search.map(item => {
    const title = item.title.toLocaleLowerCase(), text = item.text.toLocaleLowerCase();
    if (!terms.every(x => title.includes(x) || text.includes(x))) return null;
    const start = Math.max(0, text.indexOf(terms[0]) - 30);
    const rank = terms.reduce((n,x) => n + (title.includes(x)? 5:1),0);
    return { title:item.title,path:item.path,snippet:item.text.slice(start,start+155),rank };
  }).filter((x): x is SearchResult & {rank:number} => x !== null)
    .sort((a,b)=>b.rank-a.rank).slice(0,30);
}
