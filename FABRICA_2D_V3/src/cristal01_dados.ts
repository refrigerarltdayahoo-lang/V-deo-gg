// Exemplo da Fabrica 2D v3: "O Cristal" (suspense com humor). Dados do episodio: falas, tempos, cena fisica e acoes.
// O desenho fica em Cristal01.tsx. Tempos em segundos do roteiro.
import { EXTRAS } from "./cristal01_vozes";
import { Cena3 } from "./motor3/fisica3";
import { Corte, criaTempo, fala, FalaRoteiro } from "./motor3/tempo";

export const BASE = 27;
export const VOTO = 22;
export const PAUSAS: Corte[] = [];

export const FALAS: FalaRoteiro[] = [
  fala(0.5, 3.0, "lilas", "E esse é o Cristal do Rei. Ninguém toca!", "marta"),
  fala(3.4, 5.2, "amarelo", "Ninguém vai ver...", "teo"),
  fala(6.0, 7.4, "lilas", "TÉO!", "marta"),
  fala(8.4, 10.2, "amarelo", "Foi sem querer!", "teo"),
  fala(11.6, 13.4, "lilas", "A armadura... se mexeu?", "marta"),
  fala(15.0, 17.0, "vermelho", "Quem tocou no cristal?", "guarda"),
  fala(17.4, 18.8, "lilas", "Foi ele!", "marta"),
  fala(19.2, 20.8, "amarelo", "Eu?!", "teo"),
];

// Salao do castelo: x de -4,5 a 4,5, z de 0 (perto da camera) a 14 (parede do fundo).
export const TURMA: [number, number][] = [[-1.15, 2.5], [1.25, 2.7], [-2.1, 3.5], [2.15, 3.8], [-0.85, 4.3], [-2.6, 5.2], [-1.9, 5.6], [1.9, 5.4], [2.7, 5.0], [-2.9, 7.6], [-2.6, 9.2], [-0.6, 7.2], [1.4, 9.4], [-0.4, 8.9], [0.6, 9.6], [-0.2, 10.4], [-3.0, 9.6]];
export const GUARDAS: [number, number][] = [[-3.4, 12.2], [-2.4, 12.4], [2.4, 12.4], [3.4, 12.2]];

export const CENA: Cena3 = {
  limites: [-4.5, 4.5, -1, 14],
  solidos: [
    { id: "coluna1", desenho: "coluna", x: -3.9, z: 3.5, w: 0.8, d: 0.8, h: 5.5 },
    { id: "coluna2", desenho: "coluna", x: 3.9, z: 3.5, w: 0.8, d: 0.8, h: 5.5 },
    { id: "coluna3", desenho: "coluna", x: -3.9, z: 9.5, w: 0.8, d: 0.8, h: 5.5 },
    { id: "coluna4", desenho: "coluna", x: 3.9, z: 9.5, w: 0.8, d: 0.8, h: 5.5 },
    { id: "bandeira1", desenho: "estandarte", x: -1.8, y: 2.2, z: 13.95, w: 0.9, d: 0.05, h: 1.7, fundo: true },
    { id: "bandeira2", desenho: "estandarte", x: 1.8, y: 2.2, z: 13.95, w: 0.9, d: 0.05, h: 1.7, fundo: true },
    { id: "tocha1", desenho: "tocha", x: -3.0, y: 1.9, z: 13.95, w: 0.18, d: 0.05, h: 0.5, fundo: true },
    { id: "tocha2", desenho: "tocha", x: 3.0, y: 1.9, z: 13.95, w: 0.18, d: 0.05, h: 0.5, fundo: true },
    { id: "trono", desenho: "trono", x: 0, z: 13.2, w: 1.2, d: 0.8, h: 1.9 },
    { id: "pedestal", desenho: "pedestal", x: 0.9, z: 6.5, w: 0.6, d: 0.6, h: 1.05 },
  ],
  objetos: [{ id: "cristal", desenho: "cristal", x: 0.9, z: 6.5, r: 0.13, h: 0.36, massa: 2, quique: 0.4 }],
  atores: [
    { id: "marta", x: -1.6, z: 8.3, olha: 0 },
    { id: "teo", x: 0.1, z: 3.0, olha: 0, escala: 0.82 },
    { id: "guarda", x: 2.7, z: 10.6, olha: -20 },
  ],
  figurantes: [...TURMA.map(([x, z], i) => ({ x, z, escala: 0.8 + ((i * 37) % 10) / 60, semente: i })), ...GUARDAS.map(([x, z]) => ({ x, z }))],
  acoes: [
    { t: 0, quem: "marta", braco: "aponta", vira: "cristal" },
    { t: 0, quem: "teo", vira: "camera", cara: "canta" },
    { t: 1.6, quem: "teo", vira: "cristal", cara: "neutro" },
    { t: 2.6, quem: "marta", braco: "solto", vira: "camera" },
    { t: 2.0, quem: "teo", anda: [0.7, 5.85] },
    { t: 3.4, quem: "teo", cara: "sorriso" },
    { t: 5.0, quem: "teo", pega: "cristal" },
    { t: 6.0, quem: "marta", vira: "teo", cara: "grito", braco: "aponta" },
    { t: 6.1, quem: "teo", cara: "susto", vira: 100 },
    { t: 6.6, quem: "teo", joga: [2.4, 1.6] },
    { t: 7.6, quem: "marta", braco: "cintura", cara: "serio" },
    { t: 8.0, quem: "teo", vira: "camera", cara: "triste" },
    { t: 10.4, quem: "guarda", vira: "teo" },
    { t: 11.4, quem: "marta", braco: "solto", cara: "susto", vira: "guarda" },
    { t: 11.6, quem: "teo", cara: "susto", vira: "guarda" },
    { t: 11.0, quem: "guarda", pega: "cristal" },
    { t: 16.4, quem: "guarda", anda: [1.8, 7.0] },
    { t: 15.0, quem: "guarda", cara: "serio" },
    { t: 17.8, quem: "guarda", vira: "teo" },
    { t: 17.4, quem: "marta", braco: "aponta", vira: "teo" },
    { t: 19.2, quem: "teo", cara: "grito", braco: "bracos_cima", vira: "camera" },
  ],
};

export const TEMPO = criaTempo(FALAS, EXTRAS, BASE, PAUSAS);
