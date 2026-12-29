type Child = Node | string | null | false | undefined;

export function h<K extends keyof HTMLElementTagNameMap>(tag: K, props: Partial<Omit<HTMLElementTagNameMap[K], "style">> & { style?: string; data?: Record<string, string> } = {}, ...children: Child[]): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  const { style, data, ...rest } = props;
  Object.assign(node, rest);
  if (style) node.style.cssText = style;
  Object.assign(node.dataset, data);
  node.append(...children.filter((c): c is Node | string => c !== null && c !== false && c !== undefined && c !== ""));
  return node;
}

export function symbol(path: string, ink: string): SVGSVGElement {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "symbol");
  svg.style.color = ink;
  svg.innerHTML = `<path d="${path}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>`;
  return svg;
}
