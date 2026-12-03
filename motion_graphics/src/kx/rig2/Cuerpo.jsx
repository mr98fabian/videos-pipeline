// Rig v2 — dibuja una Pose. Vista frontal: el cuerpo por piezas de siempre.
// Vistas 3/4 y perfil (decisión D1 = B): cabeza y torso TRAZADOS de la hoja
// madre (vistas.json, kx_vista.py) + las mismas mangueras, cola y guantes del rig,
// enganchados a las anclas de la vista. *_izq = espejo de *_der.
// Boil en dos (15 fps) y sembrado: el mismo frame da el mismo píxel.
import React from "react";
import { INK, PAPER, TADEO_TONE, tone } from "../tokens.js";
import { RIG } from "../tadeo/poses.js";
import { Brazo, Cola, Pierna, TadeoPartes } from "../tadeo/partes.jsx";
import { poseAEst } from "./pose.js";
import { dos, hash } from "./mates.js";
import VISTAS from "./vistas.json";

const TONO = Object.fromEntries(Object.entries(TADEO_TONE).map(([k, v]) => [k, v === 0 ? PAPER : v === 1 ? INK : tone(v)]));
const cerrado = (polys) => polys.map((p) => `M ${p.map((q) => `${q[0]},${q[1]}`).join(" L ")} Z`).join(" ");
const Traza = ({ p }) => (
  <g>
    {p.rellenos.map((r, i) => <path key={i} d={cerrado(r.caminos)} fill={TONO[r.tono]} fillRule="evenodd" />)}
    <path d={cerrado(p.tinta)} fill={INK} fillRule="evenodd" />
  </g>
);

// ------------------------------------------------------------ afines (y hacia arriba)
const mul = (A, B) => [
  A[0] * B[0] + A[2] * B[1], A[1] * B[0] + A[3] * B[1], A[0] * B[2] + A[2] * B[3],
  A[1] * B[2] + A[3] * B[3], A[0] * B[4] + A[2] * B[5] + A[4], A[1] * B[4] + A[3] * B[5] + A[5],
];
const T = (x, y) => [1, 0, 0, 1, x, y];
const S = (x, y) => [x, 0, 0, y, 0, 0];
const R = (deg) => {
  const a = (deg * Math.PI) / 180;
  return [Math.cos(a), Math.sin(a), -Math.sin(a), Math.cos(a), 0, 0];
};
const cadena = (...ms) => ms.reduce((a, b) => mul(a, b));
const ap = (M, [x, y]) => [M[0] * x + M[2] * y + M[4], M[1] * x + M[3] * y + M[5]];
const svg = (M) => `matrix(${M.map((v) => v.toFixed(4)).join(" ")})`;

export const vistaDe = (view) => {
  if (!view || view === "frente") return { base: "frente", espejo: false };
  const espejo = view.endsWith("_izq");
  return { base: view.startsWith("perfil") ? "perfil" : "tres_cuartos", espejo };
};

const Parpado = ({ ojos, cierre, uid }) => (cierre > 0 ? (
  <g>
    {ojos.map((o, i) => {
      const [cx, cy] = o.c;
      const [rx, ry] = o.r;
      const h = 2 * ry * cierre;
      return (
        <g key={i}>
          <clipPath id={`${uid}-ojo${i}`}><ellipse cx={cx} cy={cy} rx={rx * 1.05} ry={ry * 1.05} /></clipPath>
          <g clipPath={`url(#${uid}-ojo${i})`}>
            <rect x={cx - rx * 1.2} y={cy + ry * 1.05 - h} width={rx * 2.4} height={h + 2} fill={TONO.T_MASK} />
            <rect x={cx - rx * 1.2} y={cy + ry * 1.05 - h - 4} width={rx * 2.4} height={7} fill={INK} />
          </g>
        </g>
      );
    })}
  </g>
) : null);

// Cuerpo en una vista lateral. est = poseAEst(pose) (miembros, cola, squash).
const CuerpoVista = ({ base, est, pose, uid, parpadeo = 0 }) => {
  const V = VISTAS[base];
  const a = V.anclas;
  const salto = est.piernas.salto || 0;
  const cad = [(a.caderas[0][0] + a.caderas[1][0]) / 2, a.caderas[0][1]];
  // torso: squash desde la cadera, inclinación alrededor de la cadera, salto
  const M = cadena(T(0, salto), T(cad[0], cad[1]), R(-est.torso.inclina), S(est.torso.sx, est.torso.sy), T(-cad[0], -cad[1]));
  const cuello = a.cuello;
  const H = cadena(M, T(cuello[0], cuello[1] + (pose.head.dy || 0) * 0.5), R(-(pose.head.tilt || 0)),
    S(est.cabeza.sx, est.cabeza.sy), T(-cuello[0], -cuello[1]));
  const torso0 = { inclina: 0, sy: 1, sx: 1 };
  const hombroRig = [RIG.hombro[0], RIG.hombro[1]];
  const brazo = (k, b, key) => {
    const h = ap(M, a.hombros[k]);
    const off = [h[0] - hombroRig[0], h[1] - hombroRig[1]];
    const est2 = { ...b, mano: [b.mano[0] - off[0], b.mano[1] - off[1]] };
    return (
      <g key={key} transform={`translate(${off[0]} ${off[1]})`}>
        <Brazo lado="D" brazo={est2} torso={torso0} salto={0} uid={`${uid}-${key}`} />
      </g>
    );
  };
  const caderaRig = [RIG.cadera[0], RIG.cadera[1]];
  const pierna = (k, obj, swap, key) => {
    const h = ap(M, a.caderas[k]);
    const off = [h[0] - caderaRig[0], h[1] - caderaRig[1]];
    const piernas = { apertura: 1, flexion: 0, pieI: 12, pieD: 12, salto: 0, objD: [obj[0] - off[0], obj[1] + salto - off[1]]  /* obj ya viene sin el salto (pose.js) */, pieSwapD: swap };
    return (
      <g key={key} transform={`translate(${off[0]} ${off[1]})`}>
        <Pierna lado="D" piernas={piernas} uid={`${uid}-${key}`} />
      </g>
    );
  };
  const colaM = cadena(M, T(a.cola[0], a.cola[1]), S(-1, 1), T(-RIG.cola.base[0], -RIG.cola.base[1]));
  return (
    <g>
      <g transform={svg(colaM)}><Cola cola={est.cola} uid={`${uid}-cola`} /></g>
      {brazo(0, est.brazoI, "bl")}
      {pierna(0, est.piernas.objI, est.piernas.pieSwapI, "pl")}
      <g transform={svg(M)}><Traza p={V.torso} /></g>
      {pierna(1, est.piernas.objD, est.piernas.pieSwapD, "pc")}
      <g transform={svg(H)}>
        <Traza p={V.cabeza} />
        <Parpado ojos={a.ojos} cierre={parpadeo} uid={uid} />
      </g>
      {brazo(1, est.brazoD, "bc")}
    </g>
  );
};

// Boil propio del rig: cambia de dibujo cada 2 frames (en dos), 3 variantes sembradas.
export const BoilRig = ({ id, frame, semilla = 0, escala = 2.4 }) => (
  <filter id={id} x="-5%" y="-5%" width="110%" height="110%">
    <feTurbulence type="fractalNoise" baseFrequency={0.018} numOctaves="2"
      seed={1 + Math.floor(hash((dos(frame) / 2) % 3, semilla) * 97)} result="n" />
    <feDisplacementMap in="SourceGraphic" in2="n" scale={escala} />
  </filter>
);

// Tadeo v2 con los pies (origen de la pose) en (x, y) px de pantalla, `alto` px de alto.
export const TadeoV2 = ({ pose, x, y, alto, uid = "t2", frame = 0, semilla = 0, parpadeo = 0, silueta = false, boil = true, mouth }) => {
  const est = poseAEst(pose, { parpadeo, mouth });
  const s = alto / RIG.alto;
  const { base, espejo } = vistaDe(pose.head.view);
  const raiz = `translate(${x} ${y}) scale(${s * (espejo ? -1 : 1)} ${-s}) translate(${pose.root.x || 0} 0) rotate(${-(pose.root.rot || 0)})`;
  const fid = `${uid}-boil`;
  return (
    <g>
      <defs>
        {boil ? <BoilRig id={fid} frame={frame} semilla={semilla} /> : null}
        {silueta ? <filter id={`${uid}-sil`}><feFlood floodColor={INK} /><feComposite in2="SourceAlpha" operator="in" /></filter> : null}
      </defs>
      <g filter={silueta ? `url(#${uid}-sil)` : undefined}>
        <g filter={boil ? `url(#${fid})` : undefined}>
          <g transform={raiz}>
            {base === "frente" ? <TadeoPartes est={est} uid={uid} /> : <CuerpoVista base={base} est={est} pose={pose} uid={uid} parpadeo={parpadeo} />}
          </g>
        </g>
      </g>
    </g>
  );
};
