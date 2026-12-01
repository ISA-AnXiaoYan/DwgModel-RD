(() => {
  "use strict";
  const byFile=window.B01DrawingMap||{};
  const inFlight=new Map(), blobs=new Map();
  const root=new URL(".",document.currentScript.src);
  async function unpack(encoded) {
    const compressed=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
    const bits=new Blob([compressed]).stream().pipeThrough(new DecompressionStream("gzip"));
    const records=JSON.parse(await new Response(bits).text());
    for(const [name,svg] of Object.entries(records))
      blobs.set(name,new Blob([svg],{type:"image/svg+xml"}));
  }
  async function image(path) {
    const pack=byFile[path];
    if(!pack)return new URL(path,root).href;
    if(!inFlight.has(pack)) inFlight.set(pack,new Promise((resolve,reject)=>{
      const script=document.createElement("script");script.src=new URL(pack,root);
      script.onload=()=>Promise.resolve(script.ready).then(resolve,reject);
      script.onerror=()=>reject(Error("本地线稿包读取失败"));
      document.head.append(script);
    }).catch(error=>{inFlight.delete(pack);throw error;}));
    await inFlight.get(pack);
    const value=blobs.get(path);
    if(!value)throw Error("图源索引与线稿包不一致");
    if(typeof value==="string")return value;
    const url=URL.createObjectURL(value);blobs.set(path,url);return url;
  }
  window.B01Media={unpack,image};
})();
