(() => {
  "use strict";
  const pictures = new Map();
  const urls = new Map();

  // A classic script can read local data when the viewer is opened via file://.
  // Decompress JSON as data without evaluating executable text.
  async function unpack(type, encoded) {
    const bytes = Uint8Array.from(atob(encoded), char => char.charCodeAt(0));
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    const value = JSON.parse(await new Response(stream).text());
    if (type === "model") {
      (window.L05Models ||= {})[value.key] = value;
    } else if (type === "drawings") {
      for (const [path, svg] of Object.entries(value)) pictures.set(path, svg);
    } else {
      for (const [path, svg] of Object.entries(value.pictures)) pictures.set(path, svg);
      window.L05Evidence.register(value.evidence);
    }
  }

  function pictureURL(path) {
    if (!pictures.has(path)) return null;
    if (!urls.has(path)) {
      urls.set(path, URL.createObjectURL(new Blob([pictures.get(path)], {type: "image/svg+xml"})));
    }
    return urls.get(path);
  }
  window.L05Portable = {unpack, pictureURL};
})();
