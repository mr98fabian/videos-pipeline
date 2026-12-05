import { registerRoot } from "remotion";
import { Composition } from "remotion";
import { MotionOverlay } from "./MotionOverlay";
import { PageFlip } from "./PageFlip";
import { AutoOverlay } from "./AutoOverlay";
import { RealCollage } from "./RealCollage";
import { Proof180 } from "./Proof180";
import { Proof2 } from "./Proof2";
import { ArchivoDemo } from "./archivo/ArchivoDemo";
import { ArchivoDemo2 } from "./archivo/ArchivoDemo2";
import { ArchivoVideo } from "./archivo/ArchivoVideo";
import { StoryVideo } from "./archivo/StoryVideo";
import { KorexVideo } from "./korex/KorexVideo";
import { KorexMotion } from "./korex/KorexMotion";
import { KxNucleo } from "./kx/KxNucleo";
import { KxPizarraPrueba } from "./kx/KxPizarra";
import { KxVideo } from "./kx/KxVideo";
import { KxTadeo, KxTadeoHoja, KxTadeoLaminaMolde, KxTadeoMolde } from "./kx/KxTadeo";
import { KxRig2Hoja, HOJA as RIG2_HOJA } from "./kx/rig2/Hoja";
import { KxRig2Escena, KxRig2Vistas } from "./kx/rig2/Escena";
import { ESCENA as RIG2_ESCENA } from "./kx/rig2/escenaPrueba";
import { DURACION_CLIPS, KxRig3Biblioteca, KxRig3Caminar, KxRig3Clips, KxRig3EscenaB, KxRig3Proto, KxRig3Swap, KxRig3Tira } from "./kx/rig3/Escena3";
import { CAM3, ESC3, ESCB } from "./kx/rig3/logica3";
import { KxRig3Cine } from "./kx/rig3/Cine3";

const WIDTH = 1080;
const HEIGHT = 1920;
const FPS = 30;

const RemotionRoot = () => {
  return (
    <>
      <Composition
        id="MotionOverlay"
        component={MotionOverlay}
        durationInFrames={FPS * 4}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{
          keyword: "INTERCEPTED",
          iconEmoji: "🔓",
          popFrame: 8,
        }}
      />
      <Composition
        id="PageFlip"
        component={PageFlip}
        durationInFrames={Math.round(FPS * 0.55)}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{
          imageA: "xf_a.png",
          imageB: "xf_b.png",
        }}
      />
      <Composition
        id="AutoOverlay"
        component={AutoOverlay}
        // duracion/fps/tamano dinamicos: pipeline.py pasa el valor real del
        // video vigente via --props (patron "dataset-render" de Remotion,
        // ver HISTORIAL_MEJORAS.md 21 jul 2026). Estos son solo fallback
        // para cuando se abre el Studio sin props.
        durationInFrames={FPS * 45}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ cues: [] }}
        calculateMetadata={({ props }) => ({
          durationInFrames: props.durationInFrames || FPS * 45,
          fps: props.fps || FPS,
          width: props.width || WIDTH,
          height: props.height || HEIGHT,
        })}
      />
      <Composition
        id="Proof180"
        component={Proof180}
        durationInFrames={160 + 160 - 18}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
      />
      <Composition
        id="Proof2"
        component={Proof2}
        durationInFrames={300}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
      />
      <Composition
        id="ArchivoVideo"
        component={ArchivoVideo}
        durationInFrames={FPS * 60}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ manifest: { scenes: [], words: [], close: { from: 0, series: "WWII Secrets", caseNo: 1, share1: "", share2: "" } } }}
        calculateMetadata={({ props }) => ({
          durationInFrames: (props.manifest && props.manifest.durationInFrames) || FPS * 60,
          fps: FPS,
          width: WIDTH,
          height: HEIGHT,
        })}
      />
      {/* STORY VIDEO — Mind Checkpoint, formato historia sobre gameplay a
          pantalla completa. Hermano de ArchivoVideo pero con fondo de VIDEO
          continuo en vez de collage de fotos recortadas. */}
      <Composition
        id="StoryVideo"
        component={StoryVideo}
        durationInFrames={FPS * 90}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ gameplaySrc: "", words: [], redWords: [], beats: [], durationInFrames: FPS * 90 }}
        calculateMetadata={({ props }) => ({
          durationInFrames: props.durationInFrames || FPS * 90,
          fps: FPS,
          width: WIDTH,
          height: HEIGHT,
        })}
      />
      {/* KOREX — piel propia del canal de finanzas satiricas (Tadeo). NO
          comparte plantilla con ArchivoVideo: ese es el expediente de
          HiddenFacts y sobre un mapache comico se lee absurdo. */}
      <Composition
        id="KxNucleo"
        component={KxNucleo}
        durationInFrames={FPS * 15}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ voice: null, pose: "", captions: [], heroMs: 0, charBox: { x: 48, y: 400, w: 420, h: 560 }, durationInFrames: FPS * 15 }}
        calculateMetadata={({ props }) => ({ durationInFrames: props.durationInFrames || FPS * 15 })}
      />
      {/* KxVideo (Fase 4): el montaje del sistema KoreX con las 6 plantillas.
          Reemplaza a KorexMotion (LEGACY, queda como referencia). */}
      <Composition
        id="KxVideo"
        component={KxVideo}
        durationInFrames={FPS * 60}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ manifest: { fps: FPS, durationInFrames: FPS * 60, scenes: [], boards: [], captions: [], hook: { text: "", pose: "confundido" } } }}
        calculateMetadata={({ props }) => ({ durationInFrames: props.manifest?.durationInFrames || FPS * 60 })}
      />
      <Composition
        id="KxPizarra"
        component={KxPizarraPrueba}
        durationInFrames={FPS * 12}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ voice: null, elements: [], seed: 1, captions: [], durationInFrames: FPS * 12 }}
        calculateMetadata={({ props }) => ({ durationInFrames: props.durationInFrames || FPS * 12 })}
      />
      <Composition
        id="KxTadeo"
        component={KxTadeo}
        durationInFrames={FPS * 13}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ linea: [{ pose: "neutro", t0: 0 }], durationInFrames: FPS * 13 }}
        calculateMetadata={({ props }) => ({ durationInFrames: props.durationInFrames || FPS * 13 })}
      />
      <Composition
        id="KxTadeoMolde"
        component={KxTadeoMolde}
        durationInFrames={1}
        fps={FPS}
        width={1320}
        height={1700}
        defaultProps={{ xc: 660, suelo: 1676, s: 1.6 }}
        calculateMetadata={({ props }) => ({ width: props.w || 1320, height: props.h || 1700 })}
      />
      <Composition
        id="KxTadeoLaminaMolde"
        component={KxTadeoLaminaMolde}
        durationInFrames={1}
        fps={FPS}
        width={1792}
        height={2400}
        defaultProps={{ pose: "decidido", xc: 896, suelo: 2300, s: 1.88 }}
        calculateMetadata={({ props }) => ({ width: props.w || 1792, height: props.h || 2400 })}
      />
      <Composition
        id="KxTadeoHoja"
        component={KxTadeoHoja}
        durationInFrames={1}
        fps={FPS}
        width={3600}
        height={2750}
        defaultProps={{ hojaMadre: "kxm/tadeo/model_sheet.png", celdas: { poses: [], cabezas: [], siluetas: [], comparacion: [], expresiones: [], miradas: [] } }}
      />
      <Composition
        id="KxRig2Hoja"
        component={KxRig2Hoja}
        durationInFrames={1}
        fps={FPS}
        width={RIG2_HOJA.ancho}
        height={RIG2_HOJA.alto}
      />
      <Composition id="KxRig2Vistas" component={KxRig2Vistas} durationInFrames={1} fps={FPS} width={2400} height={1500} />
      <Composition id="KxRig3Proto" component={KxRig3Proto} durationInFrames={ESC3.duracion} fps={FPS} width={WIDTH} height={HEIGHT} />
      <Composition id="KxRig3Caminar" component={KxRig3Caminar} durationInFrames={CAM3.duracion} fps={FPS} width={WIDTH} height={HEIGHT} />
      <Composition id="KxRig3Biblioteca" component={KxRig3Biblioteca} durationInFrames={1} fps={FPS} width={2400} height={3920} />
      <Composition id="KxRig3Swap" component={KxRig3Swap} durationInFrames={1} fps={FPS} width={WIDTH} height={HEIGHT} />
      <Composition id="KxRig3EscenaB" component={KxRig3EscenaB} durationInFrames={ESCB.duracion} fps={FPS} width={WIDTH} height={HEIGHT} />
      <Composition id="KxRig3Clips" component={KxRig3Clips} durationInFrames={DURACION_CLIPS} fps={FPS} width={WIDTH} height={HEIGHT} />
      <Composition id="KxRig3Cine" component={KxRig3Cine} durationInFrames={ESCB.duracion} fps={FPS} width={WIDTH} height={HEIGHT} />
      <Composition id="KxRig3Tira" component={KxRig3Tira} durationInFrames={1} fps={FPS} width={2400} height={900} />
      <Composition id="KxRig2Escena" component={KxRig2Escena} durationInFrames={RIG2_ESCENA.duracion} fps={FPS} width={WIDTH} height={HEIGHT} />
      <Composition
        id="KorexMotion"
        component={KorexMotion}
        durationInFrames={FPS * 60}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ manifest: { scenes: [], captions: [], hook: "", twist: "", durationInFrames: FPS * 60 } }}
        calculateMetadata={({ props }) => ({
          durationInFrames: (props.manifest && props.manifest.durationInFrames) || FPS * 60,
          fps: FPS,
          width: WIDTH,
          height: HEIGHT,
        })}
      />
      <Composition
        id="KorexVideo"
        component={KorexVideo}
        durationInFrames={FPS * 60}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ manifest: { scenes: [], words: [], hook: "", durationInFrames: FPS * 60 } }}
        calculateMetadata={({ props }) => ({
          durationInFrames: (props.manifest && props.manifest.durationInFrames) || FPS * 60,
          fps: FPS,
          width: WIDTH,
          height: HEIGHT,
        })}
      />
      <Composition
        id="ArchivoDemo2"
        component={ArchivoDemo2}
        durationInFrames={360}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
      />
      <Composition
        id="ArchivoDemo"
        component={ArchivoDemo}
        durationInFrames={360}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
      />
      <Composition
        id="RealCollage"
        component={RealCollage}
        durationInFrames={Math.round(FPS * 2.4)}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ photo: "collage_photo.png", clipping: null, stampText: "DECLASSIFIED" }}
        calculateMetadata={({ props }) => ({
          durationInFrames: props.durationInFrames || Math.round(FPS * 2.4),
          fps: props.fps || FPS,
          width: props.width || WIDTH,
          height: props.height || HEIGHT,
        })}
      />
    </>
  );
};

registerRoot(RemotionRoot);
