export interface NavItem { title: string; path: string; children?: NavItem[] }
export interface Heading { id: string; text: string; level: number }
export interface DocMetadata { title: string; lastModified?: string }
export interface DocContent {
  path: string; content: string; headings: Heading[]; metadata: DocMetadata;
  classic: string; sourceSha256: string; allowedAssets?: string[]; allowedDocuments?: string[];
}
export interface SearchEntry { title: string; path: string; text: string }
export interface SearchResult { title: string; path: string; snippet: string }
