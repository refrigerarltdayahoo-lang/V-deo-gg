// Tempo do roteiro e tempo real.
// O roteiro (falas, acoes, camera) e escrito em segundos "do roteiro". Quando uma voz fica mais longa que o
// espaco previsto, o ep_audio.py grava o tempo extra (EXTRAS) e o roteiro "espera" a voz terminar: o tempo real
// anda e o tempo do roteiro fica parado no fim da fala. A fisica sempre corre no tempo real.
export const FPS = 30;

export type Corte = { b: number; extra: number };

export type FalaRoteiro = {
  de: number; // segundos do roteiro
  ate: number;
  quem: string; // cor da legenda: branco, azul, laranja, verde, rosa, lilas, amarelo
  texto: string;
  por?: string; // id do personagem que fala (a boca mexe)
};

export const fala = (de: number, ate: number, quem: string, texto: string, por?: string): FalaRoteiro => ({ de, ate, quem, texto, por });

export type Tempo = {
  real: (t: number) => number; // segundos do roteiro -> segundos reais (depois das esperas que ja aconteceram)
  roteiro: (tr: number) => number; // segundos reais -> segundos do roteiro (para nas esperas)
  duracao: number; // segundos reais do episodio inteiro
  quadros: number;
};

export const criaTempo = (falas: FalaRoteiro[], extras: number[], base: number, pausas: Corte[] = []): Tempo => {
  const C = [...falas.map((f, i) => ({ b: f.ate, extra: extras[i] ?? 0 })), ...pausas].sort((x, y) => x.b - y.b);
  const real = (t: number) => t + C.reduce((s, c) => s + (c.b <= t ? c.extra : 0), 0);
  const roteiro = (tr: number) => {
    let acc = 0;
    for (const c of C) {
      if (tr < c.b + acc) return tr - acc;
      if (c.extra > 0 && tr < c.b + acc + c.extra) return c.b - 0.002;
      acc += c.extra;
    }
    return tr - acc;
  };
  const duracao = real(base);
  return { real, roteiro, duracao, quadros: Math.max(1, Math.round(duracao * FPS)) };
};

// Fala que esta na tela neste instante do roteiro.
export const falaEm = (falas: FalaRoteiro[], T: number) => falas.find((f) => T >= f.de && T < f.ate);

export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const suave = (x: number) => {
  const k = clamp01(x);
  return k * k * (3 - 2 * k);
};
export const mistura = (a: number, b: number, k: number) => a + (b - a) * k;

// Numero pseudoaleatorio fixo a partir de um texto e de um numero (o mesmo em toda renderizacao).
export const sorteio = (txt: string, n: number) => {
  let h = 2166136261;
  for (let i = 0; i < txt.length; i++) h = Math.imul(h ^ txt.charCodeAt(i), 16777619);
  h = Math.imul(h ^ Math.floor(n), 2654435761);
  h ^= h >>> 15;
  return ((h >>> 0) % 100000) / 100000;
};
