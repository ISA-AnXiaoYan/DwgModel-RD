/* Classic-script packages keep the viewer available on file://. */
(() => {
  "use strict";
  const base = new URL(".", document.currentScript.src);
  const loaded = new Map();
  const packages = (window.B01Geometry ||= Object.create(null));

  async function unpack(key, contentSha256, data) {
    const gzip = Uint8Array.from(atob(data), (char) => char.charCodeAt(0));
    const stream = new Blob([gzip])
      .stream()
      .pipeThrough(new DecompressionStream("gzip"));
    const bytes = await new Response(stream).arrayBuffer();
    const hash = await crypto.subtle.digest("SHA-256", bytes);
    const measured = Array.from(new Uint8Array(hash), (i) =>
      i.toString(16).padStart(2, "0"),
    ).join("");
    if (measured !== contentSha256) throw Error("浏览几何包内容指纹不匹配");
    const batch = JSON.parse(
      new TextDecoder("utf-8", { fatal: true }).decode(bytes),
    );
    if (
      batch.key !== key ||
      !Array.isArray(batch.objects) ||
      batch.units !== "mm"
    )
      throw Error("浏览几何包身份或单位不匹配");
    batch.contentSha256 = contentSha256;
    const previous = packages[key];
    if (previous && previous.contentSha256 !== contentSha256)
      throw Error("同一模型版本出现不同内容");
    packages[key] = previous || batch;
    return packages[key];
  }

  function load(entry) {
    if (!entry?.key || !entry.pack || !entry.sha256 || !entry.contentSha256)
      return Promise.reject(Error("此记录没有可载入的模型几何包"));
    const url = new URL(entry.pack, base);
    if (!url.href.startsWith(new URL("data/packs/", base).href))
      return Promise.reject(Error("模型包位置不属于本地展示目录"));
    if (!loaded.has(url.href)) {
      const promise = new Promise((resolve, reject) => {
        const tag = document.createElement("script");
        tag.src = url.href;
        tag.onload = () => {
          if (!tag.ready) {
            reject(Error("模型包缺少解码回执"));
            return;
          }
          tag.ready.then(resolve, reject);
        };
        tag.onerror = () => reject(Error("无法读取模型包 " + entry.pack));
        document.head.append(tag);
      }).catch((e) => {
        loaded.delete(url.href);
        throw e;
      });
      loaded.set(url.href, promise);
    }
    return loaded.get(url.href).then((batch) => {
      if (
        batch.key !== entry.key ||
        batch.sha256 !== entry.sha256 ||
        batch.contentSha256 !== entry.contentSha256 ||
        batch.discipline !== entry.discipline ||
        batch.runId !== entry.runId ||
        batch.revision !== entry.revision ||
        batch.counts.objects !== batch.objects.length ||
        batch.counts.objects !== entry.counts.objects
      )
        throw Error("模型索引、对象数与已加载版本不一致");
      return batch;
    });
  }
  window.B01ModelIO = { load, unpack };
})();
