const nf = (d: number) => new Intl.NumberFormat("en-GB", { maximumFractionDigits: d, minimumFractionDigits: d });

export const num = (x: number, d = 0) => nf(d).format(x);
export const pct = (x: number, d = 0) => `${nf(d).format(x * 100)}%`;
export const eur = (x: number) =>
  x >= 1000 ? `€${nf(0).format(Math.round(x / 1000))}k` : `€${nf(0).format(x)}`;
export const quarterLabel = (iso: string) => {
  const m = Number(iso.slice(5, 7));
  return `Q${Math.floor((m - 1) / 3) + 1} ${iso.slice(0, 4)}`;
};
