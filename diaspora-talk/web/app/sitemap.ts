import type { MetadataRoute } from "next";
const SITE=process.env.NEXT_PUBLIC_SITE_URL||"http://localhost:3000";
const API=process.env.NEXT_PUBLIC_API_URL;
const staticPaths=["/","/search","/editorial-policy","/privacy","/contact","/counties",...(["breaking-news","kenya-news","politics","business","celebrity-gossip","entertainment","africa","world-news","diaspora","sports","technology","county-news","lifestyle"].map(x=>`/category/${x}`))];
export default async function sitemap():Promise<MetadataRoute.Sitemap>{
 const entries:MetadataRoute.Sitemap=staticPaths.map(path=>({url:`${SITE}${path}`,lastModified:new Date(),changeFrequency:path==="/"?"hourly":"weekly",priority:path==="/"?1:0.6}));
 if(API){
  try{const r=await fetch(`${API}/counties`,{next:{revalidate:3600}});if(r.ok){const data=await r.json();for(const county of data.items||[])entries.push({url:`${SITE}/county/${county.slug}`,lastModified:new Date(),changeFrequency:"daily",priority:0.5});}}catch{}
  try{const first=await fetch(`${API}/articles?page=1&page_size=50`,{next:{revalidate:300}});if(first.ok){const data=await first.json();const total=Math.min(Number(data.total)||0,1000);const pages=Math.ceil(total/50);for(let page=1;page<=pages;page++){const pageData=page===1?data:await (async()=>{const r=await fetch(`${API}/articles?page=${page}&page_size=50`,{next:{revalidate:300}});return r.ok?r.json():{items:[]};})();for(const story of pageData.items||[])entries.push({url:`${SITE}/article/${story.slug}`,lastModified:story.published_at?new Date(story.published_at):new Date(),changeFrequency:"monthly",priority:0.7});}}}catch{}
 }
 return entries;
}
