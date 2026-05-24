// Config for `md-to-pdf` that adds client-side Mermaid rendering.
//
// Usage:
//   npx md-to-pdf --config-file scripts/render_architecture_pdf.config.js \
//                 docs/architecture.md
//
// Strategy:
//   1. After the document loads in Puppeteer's Chromium, our inline script
//      finds every <pre><code class="language-mermaid"> block (md-to-pdf's
//      default output for ```mermaid fences), copies the source text into a
//      sibling <div class="mermaid">, and removes the original <pre>.
//   2. mermaid.js is then initialized and renders every .mermaid div into SVG.
//   3. We expose window.__mermaid_done as a flag, set true once all renders
//      complete. The puppeteer `wait_until` knob waits for `networkidle0` (CDN
//      loaded) and a short post-render delay to be safe.

module.exports = {
  pdf_options: {
    format: 'A4',
    margin: { top: '18mm', bottom: '18mm', left: '15mm', right: '15mm' },
    printBackground: true,
  },
  launch_options: { headless: 'new' },
  // Wait for network to be idle (CDN script loaded) before generating.
  wait_until: 'networkidle0',
  // Inject mermaid via CDN + a small transform script.
  script: [
    {
      url: 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js',
    },
    {
      content: `
        (async () => {
          // Swap each <pre><code class="language-mermaid"> for a <div class="mermaid">
          document.querySelectorAll('pre > code.language-mermaid').forEach((codeEl) => {
            const source = codeEl.textContent;
            const div = document.createElement('div');
            div.className = 'mermaid';
            div.textContent = source;
            codeEl.parentElement.replaceWith(div);
          });
          if (window.mermaid) {
            mermaid.initialize({ startOnLoad: false, theme: 'default', securityLevel: 'loose' });
            await mermaid.run();
          }
          window.__mermaid_done = true;
        })();
      `,
    },
  ],
  stylesheet_encoding: 'utf-8',
  css: `
    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; line-height: 1.45; color: #24292f; }
    h1, h2, h3 { font-weight: 600; }
    pre { background: #f6f8fa; padding: 12px; border-radius: 6px; overflow-x: auto; font-size: 11px; }
    code { font-family: 'Cascadia Code', Consolas, 'Liberation Mono', monospace; font-size: 11.5px; }
    table { border-collapse: collapse; width: 100%; font-size: 11.5px; }
    th, td { border: 1px solid #d0d7de; padding: 6px 10px; vertical-align: top; }
    th { background: #f6f8fa; text-align: left; }
    .mermaid { background: #ffffff; padding: 8px; margin: 12px 0; }
    .mermaid svg { max-width: 100% !important; height: auto !important; }
  `,
};
