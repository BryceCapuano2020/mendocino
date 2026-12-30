import "@fontsource/libre-franklin/400.css";
import "@fontsource/old-standard-tt/400.css";
import "@fontsource/old-standard-tt/700.css";
import "./home.css";

const links = [...document.querySelectorAll<HTMLAnchorElement | SVGAElement>("a[data-map]")];
for (const link of links) {
  const mark = (on: boolean) => links.filter((l) => l.dataset.map === link.dataset.map).forEach((l) => l.classList.toggle("lit", on));
  for (const on of ["pointerenter", "focus"]) link.addEventListener(on, () => mark(true));
  for (const off of ["pointerleave", "blur"]) link.addEventListener(off, () => mark(false));
}
