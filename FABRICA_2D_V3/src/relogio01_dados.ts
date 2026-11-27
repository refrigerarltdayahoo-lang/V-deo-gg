// A Turma do Relógio, parte 1 (Fábrica 2D v3). Dados: falas, tempos, cena física e ações.
// O desenho fica em Relogio01.tsx. Tempos em segundos; ini(n) e fim(n) = começo e fim da fala n.
import { EXTRAS } from "./relogio01_vozes";
import { Cena3 } from "./motor3/fisica3";
import { Corte, criaTempo, fala, FalaRoteiro } from "./motor3/tempo";

export const BASE = 163.68;
export const VOTO = 158.48;
export const PAUSAS: Corte[] = [];

export const FALAS: FalaRoteiro[] = [
  fala(0.3, 7.87, "#ffffff", "E se, numa excursão da escola, o tempo parasse... e só você e os seus amigos continuassem se mexendo?"),
  fala(8.27, 12.68, "#ffffff", "Você é o Arthur. Oitavo ano, o que vive desenhando no caderno."),
  fala(12.98, 24.13, "#ffffff", "Do seu lado, o Juca, o bagunceiro. A Mel, que não tem medo de nada. O Pedro, que já zerou todo jogo de RPG. E o Tom, que tem medo até do escuro do ônibus."),
  fala(24.53, 27.19, "#cdb0ff", "Fila, gente! Ninguém sai de perto de mim.", "celia"),
  fala(27.49, 34.87, "#cdb0ff", "Bem-vindos à ala medieval. Aqui a regra é uma só: olhem com os olhos, não com as mãos.", "arlindo"),
  fala(35.27, 37.14, "#ffffff", "Dez segundos depois..."),
  fala(38.74, 41.89, "#ffa04a", "Olha esse relógio! Aposto que nem funciona.", "juca"),
  fala(42.09, 43.54, "#cdb0ff", "Não toca no...", "arlindo"),
  fala(43.84, 46.91, "#7be08a", "Juca... por que ele tá tocando treze vezes?", "tom"),
  fala(48.31, 50.0, "#ffffff", "E aí, tudo parou."),
  fala(51.0, 53.6, "#5fd3ff", "Ninguém se mexe... só a gente.", "pedro"),
  fala(53.9, 56.61, "#ff9ccc", "Seu Arlindo? Seu Arlindo!", "mel"),
  fala(58.01, 60.67, "#ffffff", "Cada carta tinha um nome. E um poder."),
  fala(60.97, 62.32, "#ffffff", "Mel: força."),
  fala(62.52, 63.56, "#ff9ccc", "Nossa.", "mel"),
  fala(63.96, 66.15, "#ffffff", "Pedro: velocidade."),
  fala(66.35, 68.95, "#5fd3ff", "Eu sempre soube que eu era o rápido do grupo!", "pedro"),
  fala(69.25, 70.6, "#ffffff", "Juca: voo."),
  fala(71.7, 73.39, "#ffffff", "Tom: invisível."),
  fala(73.59, 76.85, "#7be08a", "Ótimo. Agora ninguém vai me achar.", "tom"),
  fala(77.25, 78.89, "#ffffff", "E a carta do Arthur..."),
  fala(80.19, 83.32, "#ffa04a", "Um lápis?! Vai desenhar a gente fugindo!", "juca"),
  fala(83.62, 85.49, "#ffd94a", "Valeu pelo apoio, gente.", "arthur"),
  fala(86.19, 88.48, "#ffffff", "Só que nem tudo tinha parado."),
  fala(89.38, 91.98, "#ff9ccc", "Gente... elas não estavam congeladas também?", "mel"),
  fala(92.58, 93.56, "#5fd3ff", "Corre!", "pedro"),
  fala(93.86, 96.8, "#ffffff", "E cada um tentou usar o seu poder."),
  fala(99.4, 101.69, "#7be08a", "Isso foi um erro do sistema!", "tom"),
  fala(102.19, 105.39, "#ffffff", "Encurralados no fim do corredor. Sem saída."),
  fala(105.99, 109.06, "#ffffff", "Aí o Arthur fez a única coisa que sabia fazer."),
  fala(112.46, 116.68, "#ffa04a", "Ele... desenhou uma porta. E a porta era de verdade!", "juca"),
  fala(116.98, 122.43, "#5fd3ff", "Tudo o que ele desenha vira real. Isso não é o pior poder. Isso é o mais forte!", "pedro"),
  fala(122.83, 124.18, "#ffffff", "E eles testaram."),
  fala(127.38, 130.77, "#ff9ccc", "Se as armaduras descobrirem, ele vira o alvo número um.", "mel"),
  fala(131.07, 134.14, "#ffd94a", "Então ninguém pode saber. Combinado?", "arthur"),
  fala(134.44, 135.74, "#ffa04a", "Combinado!", "juca"),
  fala(136.64, 139.35, "#ffffff", "Só que o barulho acordou outra coisa."),
  fala(141.55, 143.5, "#5fd3ff", "Isso aí é... o chefão.", "pedro"),
  fala(143.8, 146.64, "#7be08a", "Eu quero voltar pra aula de matemática.", "tom"),
  fala(147.34, 150.13, "#ffd94a", "Acho que eu vou precisar de uma folha maior.", "arthur"),
  fala(151.13, 155.41, "#ffffff", "Enquanto isso, no estacionamento, o motorista do ônibus olha o relógio."),
  fala(155.71, 157.58, "#cdb0ff", "Ué... parou tudo?", "motorista"),];
export const ini = (n: number) => FALAS[n - 1].de;
export const fim = (n: number) => FALAS[n - 1].ate;

// momentos-chave
export const T_BADALA = fim(8) - 0.2; // o relógio começa a badalar
export const T_PARA = fim(9) + 0.6; // clarão: o tempo para
export const T_CARTAS = fim(12) + 0.1; // as cartas saem do relógio
export const T_ACORDA = fim(24) + 0.1; // as armaduras viram a cabeça
export const T_PORTA = fim(30) + 0.2; // o Arthur desenha a porta
export const T_SALA2 = fim(30) + 3.1; // já do outro lado
export const T_TESTE = fim(33) + 0.2; // escada, sanduíche e skate
export const T_OLHOS = fim(37) + 0.2; // a estátua abre os olhos
export const T_FORA = ini(41); // estacionamento

// Museu: x de -6,5 a 6,5; z de 0 (perto da câmera) a 16 (parede do fundo).
export const TURMA: [number, number][] = [[-3.2, 5.0], [-2.7, 6.9], [2.9, 5.3], [3.5, 7.1], [-0.7, 7.7], [1.0, 7.4], [-3.9, 8.3], [2.4, 8.8], [-1.9, 9.0]];

export const CENA: Cena3 = {
  limites: [-6.3, 6.3, -2, 15.7],
  solidos: [
    { id: "relogio", desenho: "relogio", x: 0.6, z: 10.6, w: 1.0, d: 0.6, h: 2.9, texto: String(T_BADALA) },
    { id: "band1", desenho: "estandarte", x: -3, y: 2.4, z: 15.95, w: 1, d: 0.05, h: 1.8, fundo: true },
    { id: "band2", desenho: "estandarte", x: 3, y: 2.4, z: 15.95, w: 1, d: 0.05, h: 1.8, fundo: true },
    { id: "tocha1", desenho: "tocha", x: -4.8, y: 2.0, z: 15.95, w: 0.18, d: 0.05, h: 0.5, fundo: true },
    { id: "tocha2", desenho: "tocha", x: 4.8, y: 2.0, z: 15.95, w: 0.18, d: 0.05, h: 0.5, fundo: true },
    { id: "lustre", desenho: "lustre", x: -4.4, y: 2.75, z: 6.0, w: 0.9, d: 0.1, h: 0.3, fundo: true },
    { id: "bolinha", desenho: "bolinha", x: 0.35, y: 1.75, z: 6.2, w: 0.09, d: 0.05, h: 0.09, fundo: true },
    { id: "porta", desenho: "porta_magica", x: -6.25, z: 3.6, w: 1.1, d: 0.05, h: 2.2, fundo: true, texto: `${T_PORTA},${T_SALA2}` },
    { id: "escada", desenho: "escada", x: 4.9, z: 3.4, w: 0.55, d: 0.05, h: 2.0, fundo: true, texto: String(T_TESTE) },
    { id: "sanduiche", desenho: "sanduiche", x: 2.9, y: 1.0, z: 2.6, w: 0.22, d: 0.05, h: 0.14, fundo: true, texto: String(T_TESTE + 1.0) },
    { id: "skate", desenho: "skate", x: 3.9, z: 1.9, w: 0.6, d: 0.05, h: 0.14, fundo: true, texto: String(T_TESTE + 2.0) },
  ],
  objetos: [{ id: "banco", desenho: "banco", x: -0.35, z: 5.1, r: 0.33, h: 0.45, massa: 30 }],
  atores: [
    { id: "arthur", x: 0.0, z: 3.0 },
    { id: "mel", x: -0.95, z: 3.4 },
    { id: "juca", x: 0.95, z: 3.4 },
    { id: "pedro", x: 1.85, z: 4.0 },
    { id: "tom", x: -1.85, z: 4.0 },
    { id: "arlindo", x: -1.5, z: 6.7 },
    { id: "celia", x: 1.9, z: 6.3 },
    { id: "arm1", x: 2.6, z: 9.6, massa: 260, olha: -10 },
    { id: "arm2", x: 3.8, z: 8.9, massa: 260, olha: -10 },
    { id: "arm3", x: -3.0, z: 10.6, massa: 260, olha: 10 },
    { id: "estatua", x: 0, z: 13.6, escala: 3.1, massa: 3000 },
  ],
  figurantes: TURMA.map(([x, z], i) => ({ x, z, escala: 0.82 + ((i * 37) % 10) / 70, semente: 40 + i })),
  acoes: [
    // cena 1: a excursão
    { t: 0, quem: "arthur", cara: "sorriso" },
    { t: 0, quem: "juca", cara: "risada" },
    { t: 0, quem: "tom", cara: "susto" },
    { t: ini(4), quem: "celia", braco: "acena", cara: "serio" },
    { t: fim(4), quem: "celia", braco: "solto" },
    { t: ini(5), quem: "arlindo", braco: "aponta", cara: "sorriso" },
    { t: fim(5), quem: "arlindo", braco: "cintura" },
    { t: ini(6), quem: "juca", corre: [0.6, 9.9], vel: 2.6, cara: "sorriso" },
    { t: ini(6), quem: "pedro", vira: "relogio", braco: "cruza" },
    { t: ini(6), quem: "tom", anda: [-1.3, 4.3] },
    { t: ini(7), quem: "juca", vira: 180 },
    { t: fim(7) - 0.4, quem: "juca", braco: "aponta" },
    { t: ini(8), quem: "arlindo", cara: "grito", braco: "bracos_cima", vira: "juca" },
    { t: ini(8), quem: "juca", vira: 0, cara: "susto", braco: "solto" },
    // cena 2: o tempo para (professora e guia congelam com a cara que estavam)
    { t: ini(9), quem: "tom", cara: "grito" },
    { t: T_PARA, quem: "juca", anda: [0.9, 4.6] },
    { t: ini(11), quem: "pedro", cara: "susto", vira: "camera", braco: "solto" },
    { t: ini(12) - 0.6, quem: "mel", anda: [-1.05, 5.75], cara: "susto" },
    { t: ini(12), quem: "mel", vira: "arlindo", braco: "acena" },
    { t: fim(12), quem: "mel", braco: "solto", vira: "relogio" },
    { t: T_CARTAS, quem: "arthur", vira: "relogio", cara: "susto" },
    { t: T_CARTAS, quem: "tom", vira: "relogio" },
    // cena 3: as cartas
    { t: ini(14), quem: "mel", pega: "banco", cara: "susto", vira: "camera" },
    { t: ini(14) + 0.5, quem: "mel", vira: "camera" },
    { t: ini(15), quem: "mel", cara: "risada" },
    { t: fim(15) + 0.3, quem: "mel", solta: true, cara: "sorriso" },
    { t: ini(16), quem: "pedro", teleporta: [-2.5, 3.7], cara: "risada" },
    { t: ini(18), quem: "juca", pula: 0.9, braco: "bracos_cima", cara: "grito" },
    { t: ini(18) + 0.9, quem: "juca", tomba: true },
    { t: ini(19) + 0.2, quem: "juca", levanta: true, cara: "risada", braco: "solto" },
    { t: ini(20), quem: "tom", cara: "sorriso" },
    { t: ini(21), quem: "arthur", vira: "camera", cara: "neutro" },
    { t: ini(22), quem: "juca", cara: "risada", braco: "aponta", vira: "arthur" },
    { t: ini(22), quem: "mel", cara: "risada", vira: "arthur" },
    { t: ini(22), quem: "pedro", cara: "risada", vira: "arthur" },
    { t: ini(23), quem: "arthur", cara: "triste" },
    { t: fim(23), quem: "juca", braco: "solto" },
    // cena 4: as armaduras acordam
    { t: T_ACORDA, quem: "arm1", vira: "arthur" },
    { t: T_ACORDA + 0.15, quem: "arm2", vira: "arthur" },
    { t: T_ACORDA + 0.3, quem: "arm3", vira: "arthur" },
    { t: ini(25), quem: "mel", cara: "susto", vira: "arm1" },
    { t: ini(25), quem: "arthur", cara: "susto", vira: "arm1" },
    { t: fim(25) - 0.3, quem: "arm1", anda: [-2.4, 4.6], vel: 0.9 },
    { t: fim(25) - 0.1, quem: "arm2", anda: [-2.6, 2.6], vel: 0.9 },
    { t: fim(25) + 0.1, quem: "arm3", anda: [-3.5, 6.6], vel: 0.9 },
    { t: ini(26), quem: "arthur", corre: [-5.6, 3.3], cara: "grito" },
    { t: ini(26), quem: "tom", corre: [-5.6, 4.4], cara: "grito" },
    { t: ini(26) + 0.1, quem: "juca", corre: [-4.4, 5.7], cara: "grito" },
    { t: ini(26) + 0.1, quem: "pedro", corre: [-6.4, 6.8], vel: 6, cara: "grito" },
    { t: ini(27), quem: "mel", anda: [0.5, 7.4], cara: "serio" },
    { t: ini(27) + 0.4, quem: "juca", pula: 1.0, braco: "bracos_cima" },
    { t: ini(27) + 0.85, quem: "juca", fixaY: 0.85 },
    { t: ini(27) + 1.4, quem: "tom", cara: "sorriso" },
    { t: ini(28), quem: "tom", cara: "susto" },
    { t: ini(28) + 0.4, quem: "mel", corre: [-5.2, 2.4], cara: "susto" },
    { t: ini(28) + 0.4, quem: "pedro", anda: [-5.4, 4.9], cara: "susto" },
    { t: ini(29), quem: "arm1", anda: [-3.7, 3.8], vel: 0.7 },
    { t: ini(29), quem: "arm2", anda: [-3.6, 2.2], vel: 0.7 },
    { t: ini(29), quem: "arm3", anda: [-3.9, 5.4], vel: 0.7 },
    { t: ini(30), quem: "arthur", vira: -90, braco: "aponta", cara: "serio" },
    { t: T_PORTA + 1.6, quem: "juca", fixaY: null },
    { t: T_PORTA + 1.6, quem: "arthur", cara: "sorriso", braco: "solto" },
    { t: T_PORTA + 1.7, quem: "mel", anda: [-6.0, 3.6] },
    { t: T_PORTA + 2.0, quem: "mel", teleporta: [2.6, 2.5] },
    { t: T_PORTA + 1.9, quem: "tom", anda: [-6.0, 3.6] },
    { t: T_PORTA + 2.3, quem: "tom", teleporta: [3.4, 2.9] },
    { t: T_PORTA + 2.1, quem: "pedro", anda: [-6.0, 3.6] },
    { t: T_PORTA + 2.5, quem: "pedro", teleporta: [4.1, 2.4] },
    { t: T_PORTA + 2.2, quem: "juca", anda: [-6.0, 3.6] },
    { t: T_PORTA + 2.7, quem: "juca", teleporta: [3.2, 1.9] },
    { t: T_PORTA + 2.5, quem: "arthur", anda: [-6.0, 3.6] },
    { t: T_PORTA + 2.9, quem: "arthur", teleporta: [2.2, 1.6] },
    { t: T_SALA2 - 0.3, quem: "arm1", corre: [-6.4, 3.6], vel: 4 },
    // cena 5: o segredo (outra sala: canto da frente, à direita)
    { t: T_SALA2 + 0.2, quem: "arthur", vira: "camera", cara: "neutro" },
    { t: T_SALA2 + 0.2, quem: "juca", vira: "arthur", cara: "susto" },
    { t: T_SALA2 + 0.2, quem: "mel", vira: "arthur", cara: "susto" },
    { t: T_SALA2 + 0.2, quem: "pedro", vira: "arthur", cara: "sorriso" },
    { t: T_SALA2 + 0.2, quem: "tom", vira: "arthur", cara: "susto" },
    { t: ini(32), quem: "pedro", braco: "aponta", cara: "risada" },
    { t: fim(32), quem: "pedro", braco: "solto" },
    { t: T_TESTE - 0.3, quem: "arthur", braco: "aponta", vira: 70 },
    { t: T_TESTE + 0.6, quem: "juca", anda: [4.6, 3.1], cara: "risada" },
    { t: T_TESTE + 1.0, quem: "tom", cara: "risada", vira: "sanduiche" },
    { t: T_TESTE + 2.1, quem: "arthur", braco: "bracos_cima", cara: "risada" },
    { t: ini(34), quem: "mel", cara: "serio", vira: "arthur" },
    { t: ini(34), quem: "arthur", braco: "solto", cara: "neutro", vira: "camera" },
    { t: ini(35), quem: "arthur", braco: "acena", cara: "serio" },
    { t: fim(35), quem: "arthur", braco: "solto" },
    { t: ini(36), quem: "juca", braco: "bracos_cima", cara: "sorriso" },
    { t: ini(36), quem: "mel", braco: "bracos_cima", cara: "sorriso" },
    { t: ini(36), quem: "pedro", braco: "bracos_cima", cara: "sorriso" },
    { t: ini(36), quem: "tom", braco: "bracos_cima", cara: "sorriso" },
    { t: ini(36), quem: "arthur", braco: "bracos_cima", cara: "sorriso" },
    // cena 6: a estátua
    { t: ini(37), quem: "juca", braco: "solto", vira: "estatua", cara: "susto" },
    { t: ini(37), quem: "mel", braco: "solto", vira: "estatua", cara: "susto" },
    { t: ini(37), quem: "pedro", braco: "solto", vira: "estatua", cara: "susto" },
    { t: ini(37), quem: "tom", braco: "solto", vira: "estatua", cara: "grito" },
    { t: ini(37), quem: "arthur", braco: "solto", vira: "estatua", cara: "susto" },
    { t: T_OLHOS + 0.8, quem: "estatua", anda: [0.4, 12.2], vel: 0.5 },
    { t: ini(39), quem: "tom", anda: [4.4, 1.2] },
    { t: ini(39), quem: "pedro", anda: [4.6, 2.0] },
    { t: ini(40) - 0.5, quem: "arthur", anda: [2.0, 2.4], cara: "sorriso" },
    { t: ini(40), quem: "arthur", vira: "camera" },
  ],
};

// Lá fora: o estacionamento parado no tempo.
export const CENA_FORA: Cena3 = {
  limites: [-8, 8, -2, 20],
  solidos: [
    { id: "onibus", desenho: "onibus", x: 2.6, z: 7, w: 4.2, d: 1.4, h: 2.0 },
    { id: "poste", desenho: "poste_relogio", x: -2.4, z: 6, w: 0.6, d: 0.3, h: 3.4 },
    { id: "passaros", desenho: "passaros", x: 0.6, y: 4.0, z: 9, w: 2, d: 0.05, h: 0.5, fundo: true },
  ],
  atores: [{ id: "motorista", x: -0.3, z: 3.2 }],
  acoes: [
    { t: ini(41), quem: "motorista", cara: "neutro" },
    { t: ini(42), quem: "motorista", cara: "susto", braco: "coca" },
  ],
};

export const TEMPO = criaTempo(FALAS, EXTRAS, BASE, PAUSAS);
