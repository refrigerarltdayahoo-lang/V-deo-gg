// Exemplo da Fabrica 2D v3: "O Cristal" (suspense com humor). Dados do episodio: falas, tempos, cena fisica e acoes.
// O desenho fica em Cristal01.tsx. Tempos em segundos do roteiro.
import { EXTRAS } from "./cristal01_vozes";
import { Cena } from "./motor/fisica";
import { Corte, criaTempo, fala, FalaRoteiro } from "./motor/tempo";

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

export const CENA: Cena = {
  limites: [-4.2, 5.2],
  solidos: [
    { id: "coluna1", desenho: "coluna", x: -3.4, w: 0.8, h: 3.2, fundo: true },
    { id: "coluna2", desenho: "coluna", x: 4.6, w: 0.8, h: 3.2, fundo: true },
    { id: "bandeira1", desenho: "estandarte", x: -2.0, y: 1.4, w: 0.7, h: 1.3, fundo: true },
    { id: "bandeira2", desenho: "estandarte", x: 3.3, y: 1.4, w: 0.7, h: 1.3, fundo: true },
    { id: "tocha1", desenho: "tocha", x: -0.6, y: 1.55, w: 0.16, h: 0.45, fundo: true },
    { id: "tocha2", desenho: "tocha", x: 2.4, y: 1.55, w: 0.16, h: 0.45, fundo: true },
    { id: "pedestal", desenho: "pedestal", x: 1.4, w: 0.6, h: 1.05 },
  ],
  objetos: [{ id: "cristal", desenho: "cristal", x: 1.4, y: 1.05, w: 0.26, h: 0.36, massa: 2, quique: 0.35 }],
  atores: [
    { id: "marta", x: -1.5, olha: 1 },
    { id: "teo", x: 0.0, olha: 1, escala: 0.8 },
    { id: "guarda", x: 3.6, olha: -1, deFrente: true, forca: 2 },
  ],
  acoes: [
    { t: 0, quem: "marta", braco: "aponta", olhar: "cristal" },
    { t: 0, quem: "teo", olhar: "cristal" },
    { t: 3.0, quem: "marta", braco: "solto", vira: 0 },
    { t: 2.0, quem: "teo", anda: 0.8 },
    { t: 3.4, quem: "teo", cara: "sorriso" },
    { t: 5.4, quem: "teo", pega: "cristal" },
    { t: 6.0, quem: "marta", vira: 1, cara: "grito", braco: "aponta", olhar: "teo" },
    { t: 6.2, quem: "teo", cara: "susto", olhar: "marta" },
    { t: 6.5, quem: "teo", joga: [2.0, 1.2] },
    { t: 7.6, quem: "marta", braco: "cintura", cara: "serio" },
    { t: 8.4, quem: "teo", cara: "triste" },
    { t: 10.6, quem: "guarda", vira: -1, olhar: "teo" },
    { t: 11.4, quem: "marta", braco: "solto", cara: "susto", olhar: "guarda" },
    { t: 11.6, quem: "teo", cara: "susto", olhar: "guarda" },
    { t: 13.6, quem: "guarda", pega: "cristal" },
    { t: 15.0, quem: "guarda", cara: "serio" },
    { t: 17.4, quem: "marta", braco: "aponta", olhar: "teo" },
    { t: 19.2, quem: "teo", cara: "grito", braco: "bracos_cima" },
  ],
};

export const TEMPO = criaTempo(FALAS, EXTRAS, BASE, PAUSAS);
