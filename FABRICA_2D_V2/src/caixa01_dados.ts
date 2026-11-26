// Exemplo da Fabrica 2D v2: "A Caixa que Pula" (comedia com suspense). Dados do episodio, sem desenho:
// falas, tempos, cena fisica e acoes. O desenho fica em Caixa01.tsx. Tempos em segundos do roteiro.
import { EXTRAS } from "./caixa01_vozes";
import { Cena } from "./motor/fisica";
import { Corte, criaTempo, fala, FalaRoteiro } from "./motor/tempo";

export const BASE = 33;
export const VOTO = 28;
export const PAUSAS: Corte[] = [];

export const FALAS: FalaRoteiro[] = [
  fala(0.6, 2.6, "amarelo", "Campainha? Eu não pedi nada...", "bia"),
  fala(4.2, 6.4, "laranja", "Entrega pra Bia! É frágil, hein.", "jorge"),
  fala(7.2, 9.0, "amarelo", "Frágil? De quem é?", "bia"),
  fala(9.2, 11.2, "laranja", "Não tem remetente. Boa sorte!", "jorge"),
  fala(13.0, 15.0, "azul", "Essa caixa... PULOU?!", "davi"),
  fala(15.2, 17.0, "amarelo", "Calma. Deve ser o vento.", "bia"),
  fala(19.6, 21.4, "azul", "Vento, né?", "davi"),
  fala(22.2, 24.0, "amarelo", "Davi. Abre você.", "bia"),
  fala(24.1, 25.6, "azul", "Eu?! Nem pensar!", "davi"),
];

export const CENA: Cena = {
  limites: [-4.6, 7.6],
  solidos: [
    { id: "janela", desenho: "janela", x: -1.5, y: 1.05, w: 1.5, h: 1.1, fundo: true },
    { id: "quadro", desenho: "quadro", x: -3.6, y: 1.35, w: 0.7, h: 0.55, fundo: true },
    { id: "porta", desenho: "porta", x: 3.6, w: 1.0, h: 2.15, fundo: true },
    { id: "luminaria", desenho: "luminaria", x: -0.25, w: 0.45, h: 1.6, fundo: true },
    { id: "vaso", desenho: "vaso", x: -4.25, w: 0.55, h: 1.0 },
    { id: "mesa", desenho: "mesa", x: -3.35, w: 1.1, h: 0.78 },
    { id: "sofa", desenho: "sofa", x: -1.5, w: 1.9, h: 0.9, assento: true, cor: "#e2785a" },
  ],
  objetos: [
    { id: "caixa", desenho: "caixa", x: 5.55, w: 0.5, h: 0.5, massa: 7, texto: "FRÁGIL" },
    { id: "bola", forma: "bola", x: -3.2, y: 0.78, r: 0.13, massa: 0.4, cor: "#5fb0f0" },
  ],
  atores: [
    { id: "bia", x: 0.6, olha: 1 },
    { id: "davi", x: -1.5, sentado: "sofa", olha: 1 },
    { id: "jorge", x: 6.2, olha: -1 },
  ],
  acoes: [
    { t: 0, quem: "jorge", pega: "caixa" },
    { t: 0, quem: "davi", olhar: "bia" },
    { t: 0.4, quem: "bia", cara: "neutro", olhar: "dir" },
    { t: 1.0, quem: "bia", anda: 1.6 },
    { t: 2.4, quem: "jorge", anda: 3.0 },
    { t: 4.2, quem: "jorge", cara: "sorriso" },
    { t: 6.6, quem: "jorge", solta: true },
    { t: 7.2, quem: "bia", cara: "serio", olhar: "caixa" },
    { t: 9.2, quem: "jorge", cara: "risada" },
    { t: 10.6, quem: "jorge", corre: 7.15 },
    { t: 11.4, quem: "bia", olhar: "caixa", cara: "neutro" },
    // primeiro pulo da caixa
    { t: 12.0, objeto: "caixa", empurrao: [0, 3.0], gira: 0.25 },
    { t: 12.15, quem: "bia", cara: "susto", pula: 0.35, ate: 1.1 },
    { t: 12.2, quem: "davi", cara: "susto", olhar: "caixa" },
    { t: 15.2, quem: "bia", cara: "sorriso", braco: "cintura", olhar: "davi" },
    { t: 17.1, quem: "bia", braco: "solto", olhar: "caixa" },
    // segundo pulo: a caixa voa na Bia (ela cai sozinha pela pancada)
    { t: 17.6, objeto: "caixa", empurrao: [-4.6, 2.6], gira: -0.6 },
    { t: 18.6, quem: "davi", cara: "risada", olhar: "bia" },
    { t: 21.0, quem: "bia", levanta: true, cara: "serio" },
    { t: 21.0, quem: "davi", cara: "sorriso" },
    { t: 22.2, quem: "bia", olhar: "davi", braco: "aponta" },
    { t: 24.0, quem: "bia", braco: "solto" },
    { t: 24.1, quem: "davi", cara: "susto", braco: "bracos_cima" },
    { t: 25.7, quem: "davi", braco: "solto", olhar: "caixa" },
    // toc toc: a caixa treme sozinha
    { t: 26.0, objeto: "caixa", empurrao: [0, 1.1] },
    { t: 26.5, objeto: "caixa", empurrao: [0, 1.1] },
    { t: 27.0, objeto: "caixa", empurrao: [0, 1.3] },
    { t: 26.0, quem: "bia", olhar: "caixa", cara: "susto" },
    { t: 26.0, quem: "davi", cara: "grito" },
  ],
};

export const TEMPO = criaTempo(FALAS, EXTRAS, BASE, PAUSAS);
