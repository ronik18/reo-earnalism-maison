// Certificate page: draws the verification QR code and enables Download PDF and Copy link.
// Display only: nothing is sent to the server. Without JavaScript the page still shows the link and the ID.
import qrcode from "qrcode-generator";

const SVG = "http://www.w3.org/2000/svg";

const box = document.querySelector<HTMLElement>("[data-certificate-qr]");
const url = box?.dataset.url;
if (box && url) {
  const qr = qrcode(0, "M");
  qr.addData(url);
  qr.make();
  const size = qr.getModuleCount();
  let d = "";
  for (let row = 0; row < size; row++)
    for (let col = 0; col < size; col++) if (qr.isDark(row, col)) d += `M${col} ${row}h1v1h-1z`;
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", `0 0 ${size} ${size}`);
  svg.setAttribute("shape-rendering", "crispEdges");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(SVG, "path");
  path.setAttribute("d", d);
  svg.append(path);
  box.append(svg);
  box.classList.add("is-ready");
}

const print = document.querySelector<HTMLButtonElement>("[data-certificate-print]");
if (print && typeof window.print === "function") {
  print.hidden = false;
  print.addEventListener("click", () => window.print());
}

const copy = document.querySelector<HTMLButtonElement>("[data-certificate-copy]");
if (copy?.dataset.url && navigator.clipboard) {
  const label = copy.textContent ?? "";
  copy.hidden = false;
  copy.addEventListener("click", () => {
    navigator.clipboard.writeText(copy.dataset.url ?? "").then(() => {
      copy.textContent = copy.dataset.copied ?? label;
      window.setTimeout(() => { copy.textContent = label; }, 2400);
    }, () => undefined);
  });
}
