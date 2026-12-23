"""Build the self-contained DS-001 WebGL viewer with cadquery-ocp 7.9.3.1.

Run python tools/build_viewer.py from a checkout containing the flange STEP file.
The material's contact shadows and tool marks assume this part's radial profile.
"""

from base64 import b64encode
from pathlib import Path
from struct import pack

from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
from OCP.gp import gp_Pnt, gp_Vec
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

FOLDER = Path(__file__).resolve().parents[1] / "examples" / "flange"


def geometry():
    reader = STEPControl_Reader()
    if reader.ReadFile(str(FOLDER / "flange.step")) != IFSelect_RetDone or not reader.TransferRoots():
        raise ValueError("Cannot read flange.step")
    shape = reader.OneShape()
    mesh = BRepMesh_IncrementalMesh(shape, 0.025, False, 0.12, False)
    if not mesh.IsDone():
        raise ValueError("Tessellation failed")
    vertices, indices = bytearray(), bytearray()
    faces = TopExp_Explorer(shape, TopAbs_FACE)
    while faces.More():
        face = TopoDS.Face_s(faces.Current())
        surface = BRepAdaptor_Surface(face)
        reversed_face = face.Orientation() == TopAbs_REVERSED
        location = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, location)
        points = [tri.Node(i).Transformed(location.Transformation())
                  for i in range(1, tri.NbNodes() + 1)]
        z = [pt.Z() for pt in points]
        if surface.GetType() == GeomAbs_Cylinder:
            radius = surface.Cylinder().Radius() * (-1 if reversed_face else 1)
        elif surface.GetType() == GeomAbs_Plane:
            radius = 0.0
        else:
            raise ValueError("Unexpected surface on the flange")
        # Store distinct vertices across sharp edges. Use the CAD surface normal
        # within each face to avoid facets and smoothing across annular shoulders.
        base = len(vertices) // 36 - 1
        low, high = min(z), max(z)
        for i, pt in enumerate(points, 1):
            u, v = tri.UVNode(i).Coord()
            du, dv = gp_Vec(), gp_Vec()
            surface.D1(u, v, gp_Pnt(), du, dv)
            normal = du.Crossed(dv).Normalized()
            if reversed_face:
                normal.Reverse()
            vertices.extend(pack("<9f", *pt.Coord(), *normal.Coord(), radius, low, high))
        for i in range(1, tri.NbTriangles() + 1):
            a, b, c = tri.Triangle(i).Get()
            if reversed_face:
                b, c = c, b
            indices.extend(pack("<3H", base + a, base + b, base + c))
        faces.Next()
    print(f"{len(vertices) // 36} vertices, {len(indices) // 6} triangles")
    return b64encode(vertices).decode("ascii"), b64encode(indices).decode("ascii")


HTML = r"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>DS-001 · Flange</title>
<style>
*{box-sizing:border-box}
body{margin:0;overflow:hidden;background:#112538;color:#c9dfea;font:12px system-ui,sans-serif}
main{position:fixed;inset:0;background:
  radial-gradient(ellipse at 48% 42%,#42637b66,transparent 74%),
  linear-gradient(#7ac5e30b 1px,transparent 1px) center / 36px 36px,
  linear-gradient(90deg,#7ac5e30b 1px,transparent 1px) center / 36px 36px}
canvas{width:100%;height:100%;display:block;cursor:grab;touch-action:none;outline:none}
canvas:active{cursor:grabbing}
canvas:focus-visible{outline:2px solid #78e7dc;outline-offset:-3px}
footer{position:absolute;bottom:15px;left:18px;right:18px;display:flex;justify-content:space-between;
  pointer-events:none;user-select:none;align-items:center;gap:8px;opacity:.85}
b{display:flex;align-items:center;gap:8px;font:600 12px ui-monospace,monospace;letter-spacing:1px}
svg{stroke:#7ee4dc;stroke-width:1.4;fill:none;stroke-linejoin:round}
span{font-size:11px;letter-spacing:.15px;opacity:.84}
p{position:absolute;top:44%;left:6%;right:6%;text-align:center}
@media(max-width:430px),(max-height:270px){footer{bottom:9px;left:12px;right:12px}span{font-size:10px}}
@media(max-width:300px),(max-height:205px){span{display:none}}
</style>
<main>
<canvas tabindex="0" aria-label="Interactive 3D flange"></canvas>
<footer>
<b><svg width="16" height="18" viewBox="0 0 16 18" aria-hidden="true">
<path d="M8 1 15 5V13L8 17 1 13V5Z M1 5 8 9 15 5 M8 9V17"/></svg>DS-001</b>
<span></span>
</footer>
<p hidden>WebGL 2 is required for the 3D preview.</p>
</main>
<script>
'use strict';
const canvas = document.querySelector('canvas');
const gl = canvas.getContext('webgl2', {antialias:true,alpha:true});
const params = new URLSearchParams(location.search);
const zh = (params.get('lang') || navigator.language).toLowerCase().startsWith('zh');
const hint = document.querySelector('footer span');
if (zh) {
  document.documentElement.lang = 'zh';
  canvas.ariaLabel = '三维法兰模型';
  document.querySelector('p').textContent = '三维预览需要 WebGL 2 支持。';
}
hint.textContent = zh ? '拖动旋转 · 滚轮缩放 · 双击复位' : 'Drag to orbit · Scroll to zoom · Double-click to reset';
if (matchMedia('(pointer: coarse)').matches || innerWidth < 430)
  hint.textContent = zh ? '拖动 · 双指缩放 · 双击复位' : 'Drag · Pinch · Double-tap to reset';
canvas.setAttribute('aria-description', hint.textContent);
if (!gl) {
  hint.hidden = true;
  document.querySelector('p').hidden = false;
} else {
  start();
}

function start() {
  const vs = `#version 300 es
  layout(location=0) in vec3 position;
  layout(location=1) in vec3 normal;
  layout(location=2) in vec3 profile;
  uniform mat3 rotation;
  uniform vec2 scale;
  out vec3 p, n, viewPos;
  flat out vec3 shape;
  void main() {
    p = position;
    n = rotation * normal;
    shape = profile;
    viewPos = rotation * (position - vec3(0,0,23));
    gl_Position = vec4(viewPos.xy * scale, -viewPos.z / 175., 1.);
  }`;
  const fs = `#version 300 es
  precision highp float;
  in vec3 p, n, viewPos;
  flat in vec3 shape;
  uniform mat3 rotation;
  out vec4 color;

  float band(float x, float c, float w) {
    float u = (x-c)/w;
    return exp(-u*u);
  }
  float holeDistance(vec2 q) {
    // Fold the eight equally spaced bolt stations into one 45-degree sector.
    q = abs(q);
    float along = max(max(q.x,q.y), (q.x+q.y)*0.70710678);
    return sqrt(max(0.,dot(q,q) + 73.*73. - 146.*along));
  }
  void main() {
    vec3 N = normalize(n);
    vec3 axis = rotation[2];
    float r = length(p.xy), z = p.z, bore = holeDistance(p.xy);
    float light, edge, grain, ao = 1.;
    float facing = clamp(N.z,0.,1.);
    float shift = dot(viewPos.xy,vec2(-.004,.005));
    if (shape.x == 0.) {
      // Softbox and a radial contact shadow at each shoulder.
      float slope = shift + .22*N.x + .3*N.y;
      light = .64 + .14*slope + .19*band(slope,.34,.36) + .07*band(slope,-.45,.13);
      if (z > 83.) {
        edge = min(r-32.,40.-r);
        light += .065;
      } else if (z > 71.) {
        edge = min(r-26.,32.-r);
        ao = .53 + .12*shift;
      } else if (z > 67.) {
        edge = min(r-40.,48.-r);
        ao = 1. - .34*exp(-.7*(r-40.));
      } else if (z > 21.) {
        edge = min(min(90.-r,r-48.),bore-11.);
        ao = 1. - .56*exp(-.28*(r-48.)) - .19*exp(-.055*(r-48.));
      } else if (z > 15.) {
        edge = min(bore-7.,11.-bore);
        ao = .62 - .24*exp(-.76*(11.-bore));
      } else {
        edge = min(min(90.-r,r-26.),bore-7.);
      }
      grain = r;
    } else {
      // Rolled reflections from broad and narrow strip lights on the cylinders.
      vec3 tangent = normalize(vec3(axis.y,-axis.x,0.) + vec3(1e-6,0.,0.));
      if (tangent.y < 0.) tangent = -tangent;
      float t = dot(N,tangent) + .05*shift;
      edge = min(z-shape.y,shape.z-z);
      float depth = (axis.z >= 0.) ? shape.z-z : z-shape.y;
      light = .38 + .17*t
          + .41*band(t,.56,.27) + .21*band(t,.27,.066)
          + .15*band(t,-.12,.27) + .34*band(t,-.68,.17)
          + .24*band(t,-.92,.054) + .13*band(t,.93,.045);
      if (shape.x < 0.) {
        float mouth = ((axis.z >= 0. && shape.z == 16.) ||
                       (axis.z < 0. && shape.y == 16.)) ? .73 : 1.;
        light = (.12 + .74*light) * mouth;
        ao = .18 + .74*exp(-depth/(.64*abs(shape.x)));
      } else if (shape.x < 70.) {
        ao = 1. - .37*exp(-.33*(z-shape.y));
      }
      grain = z;
    }
    float tool = sin(8.*grain) * (1.-smoothstep(.08,.50,fwidth(grain)));
    float rough = fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))));
    light = clamp(light*ao + .014*tool + .016*(rough-.5),.035,1.);
    vec3 steel = mix(vec3(.029,.08,.135),vec3(.997,1.,1.),light);
    steel += vec3(-.04,.005,.055) * (1.-abs(2.*light-1.));
    // Anti-aliased edge highlights on real shoulders, independent of triangle seams.
    float line = 1.-smoothstep(0.,max(.17,1.22*fwidth(edge)),edge);
    float rim = pow(1.-facing,4.);
    steel = mix(steel,vec3(.66,.96,.97),(.6*line+.48*rim)*(.55+.45*ao));
    color = vec4(steel,1.);
  }`;

  const program = gl.createProgram();
  for (const [type,source] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader,source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program,shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  function buffer(type, encoded) {
    const bytes = Uint8Array.from(atob(encoded), c => c.charCodeAt(0));
    gl.bindBuffer(type,gl.createBuffer());
    gl.bufferData(type,bytes,gl.STATIC_DRAW);
    return bytes.length;
  }
  buffer(gl.ARRAY_BUFFER,'__VERTICES__');
  const count = buffer(gl.ELEMENT_ARRAY_BUFFER,'__INDICES__') / 2;
  for (let k=0;k<3;k++) {
    gl.enableVertexAttribArray(k);
    gl.vertexAttribPointer(k,3,gl.FLOAT,false,36,k*12);
  }
  gl.enable(gl.CULL_FACE);
  gl.enable(gl.DEPTH_TEST);
  const rotation = gl.getUniformLocation(program,'rotation');
  const scale = gl.getUniformLocation(program,'scale');
  const clamp = (v,a,b) => Math.max(a,Math.min(v,b));
  const pose = Number(params.get('pose'));
  const fixed = params.has('pose') && Number.isFinite(pose);
  const initial = -.91 + (fixed ? (clamp(pose,0,1)-.5)*.67 : 0);
  let yaw = initial, pitch = .48, zoom = 1;
  let moving = !fixed && !matchMedia('(prefers-reduced-motion: reduce)').matches;

  function draw() {
    const w = canvas.width, h = canvas.height;
    const c = Math.cos(yaw), s = Math.sin(yaw), a = Math.cos(pitch), b = Math.sin(pitch);
    gl.uniformMatrix3fv(rotation,false,[c,0,-s,-s*b,a,-c*b,s*a,b,c*a]);
    const size = zoom*Math.min(w*.91,h*.85)/90;
    gl.uniform2f(scale,size/w,size/h);
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    gl.drawElements(gl.TRIANGLES,count,gl.UNSIGNED_SHORT,0);
  }
  function resize() {
    const d = Math.min(2,devicePixelRatio);
    canvas.width = Math.round(canvas.clientWidth*d);
    canvas.height = Math.round(canvas.clientHeight*d);
    gl.viewport(0,0,canvas.width,canvas.height);
    draw();
  }
  function reset() { moving=false; yaw=initial; pitch=.48; zoom=1; draw(); }
  function magnify(factor) { zoom=clamp(zoom*factor,.5,4); }
  function orbit(dx,dy) {
    yaw += dx*.009;
    pitch=clamp(pitch-dy*.009,-1.56,1.56);
    draw();
  }
  const pointers = new Map();
  function span() {
    const [a,b] = pointers.values();
    return Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY);
  }
  canvas.onpointerdown = e => {
    moving=false;
    pointers.set(e.pointerId,e);
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove = e => {
    const old = pointers.get(e.pointerId);
    if (!old) return;
    const distance = pointers.size===2 ? span() : 0;
    pointers.set(e.pointerId,e);
    if (distance > 0) { magnify(span()/distance); draw(); }
    else orbit(e.clientX-old.clientX,e.clientY-old.clientY);
  };
  canvas.onlostpointercapture = e => pointers.delete(e.pointerId);
  canvas.ondblclick = reset;
  canvas.addEventListener('wheel',e => {
    e.preventDefault(); moving=false;
    magnify(Math.exp(-e.deltaY*(e.deltaMode ? .035 : .001)));
    draw();
  }, {passive:false});
  canvas.onkeydown = e => {
    const keys = {ArrowLeft:[-10,0],ArrowRight:[10,0],ArrowUp:[0,-10],ArrowDown:[0,10]};
    if (e.key==='Home') reset();
    else if (e.key==='+' || e.key==='-') { magnify(e.key==='+' ? 1.1 : 1/1.1); draw(); }
    else if (Object.hasOwn(keys,e.key)) orbit(...keys[e.key]);
    else return;
    moving=false;
    e.preventDefault();
  };
  const startTime = performance.now();
  function spin(now) {
    if (!moving) return;
    yaw=initial+.33*Math.sin((now-startTime)*Math.PI/6800);
    draw();
    requestAnimationFrame(spin);
  }
  resize();
  window.addEventListener('resize',resize);
  if (moving) requestAnimationFrame(spin);
}
</script>
</html>
"""


if __name__ == "__main__":
    vertices, indices = geometry()
    html = HTML.replace("__VERTICES__", vertices).replace("__INDICES__", indices)
    (FOLDER / "model.html").write_text(html, encoding="utf-8", newline="\n")
