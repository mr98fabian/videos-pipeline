// Rig v3 — dibuja la geometría de rig.js. Un solo cuerpo deformado por huesos
// (piel LBS), miembros como tubos continuos por IK, cola por cadena, cabeza con
// sus expresiones (frente) o trazada (perfil). Boil en dos y sembrado.
import React from "react";
import { INK } from "../tokens.js";
import { RIG } from "../tadeo/poses.js";
import { BrazoEspina, CabezaPartes, Cola, Guante, Pie, PiernaEspina, TONOS_TADEO, cerradoSVG } from "../tadeo/partes.jsx";
import { BoilRig } from "../rig2/Cuerpo.jsx";
import VISTAS from "../rig2/vistas.json";
import { PIEL_FRENTE, VISTA_FRENTE, armar, pielConSwap, pielPerfil, vistaPerfil } from "./rig.js";
import SWAPS from "./swaps.json";
import { aplanar, registrarExpresiones } from "./actuacion.js";
import BIBLIA from "../rig2/biblia.json";
import PESOS from "./pesos.json";
import CORR from "./correctivos.json";

registrarExpresiones(BIBLIA.expresiones_nuevas);
VISTA_FRENTE.ajustes = PESOS.ajustes;
VISTA_FRENTE.correctivos = CORR.correctivos;
const VP = { ...vistaPerfil(VISTAS.perfil), correctivos: CORR.correctivos };
const PIEL_P = pielPerfil(VISTAS.perfil);
const tono = (t) => (t === "INK" ? INK : TONOS_TADEO[t]);
const mtx = (M) => `matrix(${M.map((v) => v.toFixed(4)).join(" ")})`;

const Capa = ({ capas }) => capas.map((c, i) => <path key={i} d={cerradoSVG(c.polys)} fill={tono(c.tono)} fillRule="evenodd" />);
const Traza = ({ p }) => (
  <g>
    {p.rellenos.map((r, i) => <path key={i} d={cerradoSVG(r.caminos)} fill={TONOS_TADEO[r.tono]} fillRule="evenodd" />)}
    <path d={cerradoSVG(p.tinta)} fill={INK} fillRule="evenodd" />
  </g>
);
const Parpado = ({ ojos, cierre, uid }) => (cierre > 0 ? ojos.map((o, i) => {
  const [cx, cy] = o.c;
  const [rx, ry] = o.r;
  const h = 2 * ry * cierre * 1.05;
  return (
    <g key={i}>
      <clipPath id={`${uid}-o${i}`}><ellipse cx={cx} cy={cy} rx={rx * 1.05} ry={ry * 1.05} /></clipPath>
      <g clipPath={`url(#${uid}-o${i})`}>
        <rect x={cx - rx * 1.2} y={cy + ry * 1.05 - h} width={rx * 2.4} height={h + 2} fill={TONOS_TADEO.T_MASK} />
        <rect x={cx - rx * 1.2} y={cy + ry * 1.05 - h - 4} width={rx * 2.4} height={7} fill={INK} />
      </g>
    </g>
  );
}) : null);

// Geometría de un frame: pose v3 → huesos, piel, tubos (memorizable por quien llame).
const PIELES = {};
const pielDe = (swaps = []) => {
  const id = swaps.find((s) => SWAPS.swaps[s] && SWAPS.swaps[s].parte === "torso");
  if (!id) return PIEL_FRENTE;
  if (!PIELES[id]) PIELES[id] = pielConSwap(PIEL_FRENTE, SWAPS.swaps[id]);
  return PIELES[id];
};
export const geometria = (pose, perfil = false) => (perfil ? armar(VP, PIEL_P, pose) : armar(VISTA_FRENTE, pielDe(pose.swaps), pose));

export const Tadeo3 = ({ pose: pose0, x, y, alto, uid = "t3", frame = 0, semilla = 0, parpadeo = 0, silueta = false, boil = true, perfil = false, espejo = false, fantasmas = [] }) => {
  const pose = aplanar(pose0);
  const g = geometria(pose, perfil);
  const s = alto / RIG.alto;
  const fid = `${uid}-boil`;
  const pies = (l) => BIBLIA.pies[g.piernas[l].pie];
  const cara = { ...pose.cara, parpadoI: Math.max(pose.cara.parpadoI, parpadeo), parpadoD: Math.max(pose.cara.parpadoD, parpadeo) };
  const piel = g.piel;
  return (
    <g>
      <defs>
        {boil ? <BoilRig id={fid} frame={frame} semilla={semilla} /> : null}
        {silueta ? <filter id={`${uid}-sil`}><feFlood floodColor={INK} /><feComposite in2="SourceAlpha" operator="in" /></filter> : null}
      </defs>
      <g filter={silueta ? `url(#${uid}-sil)` : undefined}>
        <g filter={boil ? `url(#${fid})` : undefined}>
          <g transform={`translate(${x} ${y}) scale(${s * (espejo ? -1 : 1)} ${-s})`}>
            {perfil ? null : <Capa capas={piel.tapon} />}
            <Cola cola={{ rizo: 0.3, alza: 0 }} espina={g.cola.e} uid={`${uid}-cola`} />
            {perfil ? null : <Capa capas={piel.cuello} />}
            {["I", "D"].map((l) => <BrazoEspina key={`b${l}`} lado={g.brazos[l].lado} e={g.brazos[l].e} parte="tubo" estira={g.brazos[l].estira} uid={`${uid}-${l}`} />)}
            {["I", "D"].map((l) => <PiernaEspina key={`p${l}`} lado={g.piernas[l].lado} e={g.piernas[l].e} swap={pies(l)} grosor={g.piernas[l].grosor} uid={`${uid}-${l}`} />)}
            {perfil
              ? Object.keys(piel).map((k) => <Capa key={k} capas={piel[k]} />)
              : (piel.torso ? ["torso", "panza", "sombras", "halo", "tinta"] : Object.keys(piel).filter((k) => k !== "tapon" && k !== "cuello"))
                .map((k) => <Capa key={k} capas={piel[k]} />)}
            <g transform={mtx(g.Ms.cabeza)}>
              {perfil ? (
                <g><Traza p={VISTAS.perfil.cabeza} /><Parpado ojos={VP.ojos} cierre={parpadeo} uid={uid} /></g>
              ) : (
                <CabezaPartes cabeza={{ inclina: 0, gira: pose.cabeza.gira || 0, dx: 0, dy: 0, sx: 1, sy: 1 }} cara={cara}
                  mirada={pose.mirada} orejas={pose.orejas} mechon={0} uid={uid} />
              )}
            </g>
            {fantasmas.map((f, i) => (
              <g key={`f${i}`} opacity={f.op}>
                {f.tipo === "pie"
                  ? <g transform={`translate(${f.x} ${f.y})`}><Pie lado={f.lado} swap={BIBLIA.pies[f.pie]} /></g>
                  : <Guante tipo={f.guante} lado={f.lado} x={f.x} y={f.y} angulo={f.ang} espejo={f.lado === "D" ? -1 : 1} />}
              </g>
            ))}
            {["I", "D"].map((l) => <BrazoEspina key={`g${l}`} lado={g.brazos[l].lado} e={g.brazos[l].e} parte="guante" guante={g.brazos[l].guante} giro={g.brazos[l].giro} uid={`${uid}-${l}`} />)}
          </g>
        </g>
      </g>
    </g>
  );
};
