// Dom Ambra: clouds -> house -> floor -> apartment -> 360 tour. Geometry and light come from build/*.py (Blender).
// World data keeps Blender axes (x east, y north, z up); the root groups are turned to three.js axes.
import * as THREE from 'three';
import { Reflector } from './lib/Reflector.js';

const $ = id => document.getElementById(id), A = 'a/';
const V = (x, y, z) => new THREE.Vector3(x, z, -y);                 // Blender -> three
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), mixn = (a, b, t) => a + (b - a) * t;
const ease = t => t < .5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2, smooth = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches, touch = matchMedia('(hover:none)').matches;
const num = x => x.toFixed(1).replace('.', ',') + ' м²';
const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html) e.innerHTML = html; return e; };

const FLOORS = [
  { k: '#cfa9f0', n: 'Лобби и отдых', s: 'лаунж, фитнес, спа', type: 'gnd', units: ['LB', 'LG', 'FT', 'SP'] },
  { k: '#92c8f5', n: 'Второй этаж', s: '3 квартиры', type: 'typ', units: ['B', 'A', 'C'] },
  { k: '#9fdc9c', n: 'Третий этаж', s: '3 квартиры', type: 'typ', units: ['B', 'A', 'C'] },
  { k: '#ffd766', n: 'Четвёртый этаж', s: '3 квартиры', type: 'typ', units: ['B', 'A', 'C'] },
  { k: '#ffa184', n: 'Пентхаусы', s: '2 с террасами', type: 'top', units: ['P', 'P2'] },
];
// rect: x0, y0, x1, y1 on the floor; src: whose renders are used; mx: mirrored
const UNITS = {
  A: { rect: [-4, -8.7, 4, .6], k: '#bfe0b4' }, B: { rect: [-14, -8.7, -4, 6.5], k: '#fbc7a2' }, C: { rect: [4, -8.7, 15.5, 6.5], k: '#b3d3f2' },
  P: { rect: [-14, -8.6, 0, 6.5], poly: [[-14, -8.6], [0, -8.6], [0, .6], [-4, .6], [-4, 6.5], [-14, 6.5]], k: '#fbc7a2' }, P2: { rect: [0, -8.6, 14, 6.5], poly: [[0, -8.6], [15.2, -8.6], [15.2, 6.5], [4, 6.5], [4, .6], [0, .6]], k: '#b3d3f2', src: 'P', mx: true },
  LB: { rect: [-4, -6.5, 4, .6], k: '#f7e2a4' }, LG: { rect: [-14, -6.5, -4, 6.5], k: '#fbc7a2' }, FT: { rect: [4, -6.5, 15.5, -.2], k: '#bfe0b4' }, SP: { rect: [4, -.2, 15.5, 6.5], k: '#a9e0e4' },
};
const PLAN = { w: 33.4, h: 19.4, x: .75, y: -1.05, cam: 80 };

// ------------------------------------------------------------------ renderer
THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace('color = agxDefaultContrastApprox( color );', // the "medium high contrast" look used in the renders
  'color = agxDefaultContrastApprox( color ); color = pow( color, vec3( 1.22 ) ); { float l_ = dot( color, vec3( .2126, .7152, .0722 ) ); color = l_ + 1.22 * ( color - l_ ); }');
let R;
try { R = new THREE.WebGLRenderer({ canvas: $('gl'), antialias: true, powerPreference: 'high-performance' }); } catch (e) { fail('Для просмотра нужен WebGL. Включите аппаратное ускорение или откройте страницу в другом браузере.'); throw e; }
R.toneMapping = THREE.AgXToneMapping; R.toneMappingExposure = 1.75; R.localClippingEnabled = true;
const cam = new THREE.PerspectiveCamera(35, 1, .5, 9000), scene = new THREE.Scene(), W = new THREE.Group(); W.rotation.x = -Math.PI / 2; scene.add(W);
const clip = new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e4), FOG = new THREE.Color(.135, .1, .15); scene.fog = new THREE.FogExp2(FOG, .0017);
let pr = Math.min(devicePixelRatio || 1, touch ? 1.75 : 2), vw = 1, vh = 1, portrait = false, dirty = 9;
function fail(t) { $('err').textContent = t; $('err').hidden = false; }

// ------------------------------------------------------------------ loading
let got = 0; const TOTAL = { v: 9.5e6 }; const wait = [];
function progress(n) { got += n; const p = Math.min(99, got / TOTAL.v * 100); document.querySelector('#bar i').style.width = p + '%'; $('pct').textContent = `Загружаем дом, ${(got / 1e6).toFixed(1).replace('.', ',')} МБ`; }
async function bytes(u) {
  const r = await fetch(A + u); if (!r.ok) throw Error(u + ' ' + r.status); if (!r.body) { const b = await r.arrayBuffer(); progress(b.byteLength); return b; }
  const rd = r.body.getReader(), c = []; let n = 0; for (; ;) { const { done, value } = await rd.read(); if (done) break; c.push(value); n += value.length; progress(value.length); }
  const o = new Uint8Array(n); n = 0; for (const x of c) { o.set(x, n); n += x.length; } return o.buffer;
}
async function bin(u) { // gzip + base64 in a JSON string, see build/b64.py
  const s = atob(new TextDecoder().decode(await bytes(u + '.b.json')).slice(1, -1)), b = new Uint8Array(s.length); for (let i = 0; i < b.length; i++) b[i] = s.charCodeAt(i);
  return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}
const json = async u => JSON.parse(new TextDecoder().decode(await bytes(u)));
async function tex(u, o = {}) {
  const b = await bytes(u), url = URL.createObjectURL(new Blob([b])), im = new Image(); im.src = url; await im.decode(); URL.revokeObjectURL(url);
  const t = new THREE.Texture(im); t.colorSpace = o.raw ? THREE.NoColorSpace : THREE.SRGBColorSpace; t.anisotropy = 8; if (o.rep) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  if (o.nomip) { t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; } t.needsUpdate = true; return t;
}

// ------------------------------------------------------------------ shaders shared by sky, water and glass
const TM = '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n';
const SKY = `uniform sampler2D sky; vec3 skyc(vec3 d){ vec2 u=vec2(atan(d.z,d.x)*.15915494+.5, asin(clamp(d.y,-1.,1.))*.31830989+.5); vec3 c=textureLod(sky,u,0.).rgb; return c*1.6; }`;
const U = { sky: { value: null }, waves: { value: null }, time: { value: 0 } };
const wv = 'varying vec3 wp; void main(){ vec4 w=modelMatrix*vec4(position,1.); wp=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }';

async function buildExterior() {
  const [ext, sky, waves, clouds, lmB, lmS, ...tx] = await Promise.all([json('ext.json'), tex('sky.jpg', { nomip: true }), tex('tx_waves.jpg', { rep: true, raw: true }), tex('clouds.webp'), tex('lm_BLD.webp'), tex('lm_SITE.webp'), ...['trav', 'pave', 'deck', 'grass', 'sand', 'mosaic'].map(n => tex(`tx_${n}.jpg`, { rep: true }))]);
  const T = {}; ['trav', 'pave', 'deck', 'grass', 'sand', 'mosaic'].forEach((n, i) => T[n] = tx[i]); lmB.channel = lmS.channel = 1; U.sky.value = sky; U.waves.value = waves; sky.wrapS = THREE.RepeatWrapping;
  // sky
  const dome = new THREE.Mesh(new THREE.SphereGeometry(6000, 48, 32), new THREE.ShaderMaterial({ uniforms: U, side: THREE.BackSide, depthWrite: false, vertexShader: wv, fragmentShader: `varying vec3 wp;${SKY} void main(){ vec3 d=normalize(wp-cameraPosition); d.y=max(d.y,.003); gl_FragColor=vec4(skyc(normalize(d)),1.); ${TM} }` })); dome.frustumCulled = false; dome.renderOrder = -10; dome.onBeforeRender = (r, s, c) => { dome.position.copy(c.position); dome.updateMatrixWorld(); }; scene.add(dome);
  const es = new THREE.Scene(), ed = new THREE.Mesh(new THREE.SphereGeometry(50, 32, 24), new THREE.ShaderMaterial({ uniforms: U, side: THREE.BackSide, toneMapped: false, vertexShader: wv, fragmentShader: `varying vec3 wp;${SKY} void main(){ vec3 d=normalize(wp); vec3 c=skyc(d); if(d.y<0.) c=mix(c,vec3(.16,.09,.05),.6); gl_FragColor=vec4(c,1.); }` })); es.add(ed);
  const pm = new THREE.PMREMGenerator(R), env = pm.fromScene(es, 0, 1, 100).texture;

  // materials
  const LMC = THREE.ShaderChunk.lights_fragment_maps.replace(/iblIrradiance \+= getIBLIrradiance\( geometryNormal \);/, '');
  const mats = m => {
    const cp = [clip];
    if (m.elev) return new THREE.MeshBasicMaterial({ map: elev[m.elev], color: new THREE.Color(3.25, 2.7, 2.1), clippingPlanes: cp, fog: false, side: THREE.DoubleSide });
    if (m.emit) return new THREE.MeshBasicMaterial({ color: new THREE.Color(...m.emit).multiplyScalar(.45), clippingPlanes: cp, fog: false });
    if (m.name === 'glass') return new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, side: THREE.DoubleSide, clipping: true, clippingPlanes: cp,
      vertexShader: 'varying vec3 wp,wn;\n#include <clipping_planes_pars_vertex>\nvoid main(){ vec4 w=modelMatrix*vec4(position,1.); wp=w.xyz; wn=mat3(modelMatrix)*normal; vec4 mvPosition=viewMatrix*w; gl_Position=projectionMatrix*mvPosition;\n#include <clipping_planes_vertex>\n}',
      fragmentShader: `varying vec3 wp,wn;\n#include <clipping_planes_pars_fragment>\n${SKY} void main(){\n#include <clipping_planes_fragment>\n vec3 v=normalize(wp-cameraPosition),n=normalize(wn); if(dot(v,n)>0.) n=-n; vec3 r=reflect(v,n); float f=.05+.95*pow(1.+dot(v,n),4.5); r.y=abs(r.y)+.01; gl_FragColor=vec4(skyc(normalize(r)),f*.85); ${TM} }`
    });
    const col = new THREE.Color(...(m.tex ? [1, 1, 1] : m.color)), map = m.tex ? T[m.tex] : null, leaf = m.group === 'LEAF' || m.name === 'olive' || m.name === 'leaf';
    if (m.vc) return new THREE.MeshBasicMaterial({ color: col.multiplyScalar(ext.rng * (leaf ? 1.5 : 1.15)), map, vertexColors: true, side: leaf ? THREE.DoubleSide : THREE.FrontSide, clippingPlanes: m.group === 'PROP' ? cp : null });
    const s = new THREE.MeshStandardMaterial({ color: col, map, roughness: m.rough, metalness: m.metal, lightMap: m.group === 'BLD' ? lmB : lmS, lightMapIntensity: Math.PI * ext.rng * 1.12, envMap: env, envMapIntensity: m.metal ? 1.1 : .55, clippingPlanes: m.group === 'BLD' ? cp : null });
    s.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_maps>', LMC); }; return s;
  };
  const elev = {}; await Promise.all(['typS', 'typN', 'typW', 'typE', 'gndS', 'gndN', 'gndW', 'gndE', 'topS', 'topN', 'topW'].map(async n => elev[n] = await tex(`el_${n}.jpg`)));
  const parts = ['BLD', 'BLD_glass', 'BLD_elev', 'BLD_emit', 'PROP', 'PROP_emit', 'SITE', 'SITE_emit', 'LEAF', 'OUT'];
  await Promise.all(parts.map(async p => {
    const [list, buf] = await Promise.all([json(`g_${p}.json`), bin(`g_${p}`)]);
    for (const m of list) {
      const n = m.n, u16 = new Uint16Array(buf, m.off, n * 12), i8 = new Int8Array(buf, m.off, n * 24), pos = new Float32Array(n * 3), nor = new Int8Array(n * 3), uv = new Float32Array(n * 2), ex = new Uint16Array(n * (m.vc ? 3 : 2));
      for (let i = 0; i < n; i++) {
        const a = i * 12; for (let k = 0; k < 3; k++) { pos[i * 3 + k] = m.lo[k] + u16[a + k] / 65535 * m.sc[k]; nor[i * 3 + k] = i8[i * 24 + 8 + k]; }
        uv[i * 2] = u16[a + 6] / 65535 * m.us + m.uo[0]; uv[i * 2 + 1] = u16[a + 7] / 65535 * m.us + m.uo[1]; if (m.vc) { ex[i * 3] = u16[a + 8]; ex[i * 3 + 1] = u16[a + 9]; ex[i * 3 + 2] = u16[a + 10]; } else { ex[i * 2] = u16[a + 8]; ex[i * 2 + 1] = u16[a + 9]; }
      }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3, true)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setAttribute(m.vc ? 'color' : 'uv1', new THREE.BufferAttribute(ex, m.vc ? 3 : 2, true));
      g.setIndex(new THREE.BufferAttribute(m.i32 ? new Uint32Array(buf, m.ioff, m.i) : new Uint16Array(buf, m.ioff, m.i), 1));
      const o = new THREE.Mesh(g, mats(m)); if (m.name === 'glass') o.renderOrder = 5; W.add(o);
    }
  }));

  // sea
  const water = `uniform sampler2D waves; uniform float time; vec3 nrm(vec2 p,float s){ vec3 a=texture2D(waves,p*s+vec2(time*.008,time*.011)).xyz+texture2D(waves,p.yx*s*2.7-vec2(time*.013,time*.006)).xyz-1.; return a; }`;
  const sea = new THREE.Mesh(new THREE.CircleGeometry(5200, 64), new THREE.ShaderMaterial({ uniforms: U, vertexShader: wv, fragmentShader: `varying vec3 wp;${SKY}${water} void main(){ vec3 v=wp-cameraPosition; float D=length(v); v/=D; vec3 a=nrm(wp.xz,.035); float k=.34/(1.+D*.004); vec3 n=normalize(vec3(a.x*k,1.,a.y*k)); vec3 r=reflect(v,n); r.y=abs(r.y)+.015; float f=.03+.97*pow(1.-max(dot(-v,n),0.),5.); vec3 c=mix(vec3(.012,.03,.055),skyc(normalize(r)),clamp(f*1.1,0.,.86)); float sh=smoothstep(-52.,-20.,-wp.z)*step(abs(wp.x),170.); c=mix(c,vec3(.05,.1,.12),sh*.5); c=mix(c,skyc(normalize(vec3(v.x,.004,v.z))),smoothstep(900.,4600.,D)); gl_FragColor=vec4(c,1.); ${TM} }` }));
  sea.position.set(0, 0, -5.5); W.add(sea);
  // land behind the plot
  const land = new THREE.Mesh(new THREE.PlaneGeometry(5000, 2500, 90, 50), new THREE.MeshBasicMaterial({ color: new THREE.Color(.016, .016, .019) })); { const p = land.geometry.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i) + 1250 - 32, d = Math.hypot(x, y); p.setY(i, y); p.setZ(i, d < 170 ? -3.4 : d < 260 ? -.6 : Math.max(0, d - 420) * .11 * (.55 + .45 * Math.sin(x * .006 + 1) * Math.cos(y * .004 + x * .002)) - .6); } } W.add(land);
  // neighbours with lit windows
  const B = ext.box, bx = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.ShaderMaterial({ uniforms: { fc: { value: FOG } }, vertexShader: 'varying vec3 lp,sz; flat varying vec3 nn; flat varying float sd; varying float dd; attribute float seed; void main(){ sz=vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz)); lp=(position+.5)*sz; nn=normal; sd=seed; vec4 m=viewMatrix*modelMatrix*instanceMatrix*vec4(position,1.); dd=-m.z; gl_Position=projectionMatrix*m; }',
    fragmentShader: `varying vec3 lp,sz; flat varying vec3 nn; flat varying float sd; varying float dd; uniform vec3 fc; float h(vec2 p){ return fract(sin(dot(p,vec2(12.9,78.2))+sd*43.)*43758.5); } void main(){ vec3 c=vec3(.03,.025,.034)*(.55+.45*nn.z+.25*max(0.,-nn.x)+.2*max(0.,-nn.y)); if(abs(nn.z)<.5){ float u=abs(nn.x)>.5?lp.y:lp.x; vec2 q=vec2(u/3.1,(lp.z-20.)/3.1),i=floor(q),f=fract(q); float w=step(.16,f.x)*step(f.x,.84)*step(.2,f.y)*step(f.y,.82); float r=h(i+nn.xy*7.); vec3 l=mix(vec3(1.5,.72,.28),vec3(1.3,.95,.6),h(i+3.)); c=mix(c,r>.66?l*(.3+.6*r):vec3(.03,.035,.055),w*step(0.,q.y)); } c=mix(fc,c,exp(-dd*dd*.0000035)); gl_FragColor=vec4(c,1.); ${TM} }` }), B.length);
  { const m = new THREE.Matrix4(), sd = new Float32Array(B.length); B.forEach((b, i) => { m.makeScale(b[3], b[4], b[5] + 20).setPosition(b[0], b[1], b[2] + b[5] / 2 - 10); bx.setMatrixAt(i, m); sd[i] = b[6]; }); bx.geometry.setAttribute('seed', new THREE.InstancedBufferAttribute(sd, 1)); bx.frustumCulled = false; } W.add(bx);

  // trees around the neighbours
  { const n = touch ? 700 : 1300, B_ = [[0, 0, 0, 1], [.75, .1, -.2, .62], [-.6, .5, -.1, .66], [-.2, -.75, -.15, .6], [.25, .3, .62, .6]], P_ = [], C_ = []; B_.forEach(b => { const s = new THREE.IcosahedronGeometry(b[3], 2), p = s.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), k = 1 + .16 * Math.sin(x * 9 + y * 7 + b[0] * 9) * Math.cos(z * 8 + x * 5), Z = z * k + b[2], l = clamp((Z + .9) / 2.1, 0, 1) ** 1.6 * (.7 + .3 * Math.sin(x * 13 + z * 17)); P_.push(x * k + b[0], y * k + b[1], Z); C_.push(.003 + l * .017, .004 + l * .02, .003 + l * .019); } }); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P_, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C_, 3));
    const t = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ vertexColors: true }), n), m = new THREE.Matrix4(); let q = 11, i = 0; const rn = () => (q = q * 16807 % 2147483647) / 2147483647; while (i < n) { const a = -.12 + rn() * 3.4, d = 46 + rn() ** .8 * 430, x = Math.cos(a) * d, y = Math.sin(a) * d * .9 + 10; if (y < -24 || (Math.abs(x) < 42 && y < 32) || (y > 16.5 && y < 28)) continue; const r = 1.5 + rn() * 1.6; m.makeScale(r, r, r * (.8 + rn() * .5)).setPosition(x, y, r * .7 + Math.max(0, d - 150) * .1); t.setMatrixAt(i++, m); } t.frustumCulled = false; W.add(t); }

  // lamp halos and town lights
  const halo = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, '#fff'); g.addColorStop(.1, '#fffc'); g.addColorStop(.3, '#fff3'); g.addColorStop(1, '#fff0'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); })();
  const pts = (list, size, color, fog) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(list.flatMap(p => p.slice(0, 3)), 3)); const p = new THREE.Points(g, new THREE.PointsMaterial({ map: halo, size, color, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, fog, toneMapped: false, clippingPlanes: [clip] })); p.renderOrder = 6; p.frustumCulled = false; W.add(p); return p; };
  pts(ext.glow.filter(g => !g[4]), 1.5, new THREE.Color(1, .55, .25).multiplyScalar(.75), false); pts(ext.glow.filter(g => g[4]), 3.6, new THREE.Color(1, .42, .14), false);
  const tl = []; let s = 7; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647; for (let i = 0; i < 900; i++) { const a = -.1 + rnd() * 3.35, d = 260 + rnd() ** .7 * 900; tl.push([Math.cos(a) * d, Math.sin(a) * d + 20, 2 + Math.max(0, d - 420) * .07 + rnd() * 6]); } pts(tl, 7, new THREE.Color(1, .6, .3).multiplyScalar(.8), false);

  // pool with a true reflection of the house
  const rs = touch ? 768 : 1280, pool = new Reflector(new THREE.PlaneGeometry(22, 7), { textureWidth: rs, textureHeight: rs * .6 | 0, multisample: 0, clipBias: .01, shader: { name: 'pool', uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null }, waves: U.waves, time: U.time }, vertexShader: 'uniform mat4 textureMatrix; varying vec4 vu; varying vec3 wp; void main(){ vu=textureMatrix*vec4(position,1.); vec4 w=modelMatrix*vec4(position,1.); wp=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }', fragmentShader: `uniform sampler2D tDiffuse; varying vec4 vu; varying vec3 wp; ${water} void main(){ vec3 a=nrm(wp.xz,.16); vec3 v=normalize(cameraPosition-wp),n=normalize(vec3(a.x*.10,1.,a.y*.10)); vec2 u=vu.xy/vu.w+a.xy*vec2(.012,.03); float f=.04+.96*pow(1.-max(dot(v,n),0.),4.); vec3 c=texture2D(tDiffuse,u).rgb; gl_FragColor=vec4(c,clamp(f*1.1,.05,.8)); ${TM} }` } });
  pool.material.transparent = true; pool.material.depthWrite = false; pool.renderOrder = 3; pool.position.set(1, -21.5, -.07); W.add(pool); X.pool = pool;

  // floor highlights
  FLOORS.forEach((f, i) => {
    const z0 = i ? ext.lv[i] - .46 : .02, z1 = i < 4 ? ext.lv[i + 1] - .47 : ext.roof + .06, b = i === 0 ? [-15.35, -9.55, 16.85, 7.55, 2.3] : i === 4 ? [-15.1, -9.2, 16.6, 7.35, 2.3] : [-15.1, -8.8, 16.6, 7.15, 2.3], P = [];
    for (const [cx, cy, a, r] of [[b[2] - b[4], b[1] + b[4], -90, b[4]], [b[2] - .6, b[3] - .6, 0, .6], [b[0] + .6, b[3] - .6, 90, .6], [b[0] + b[4], b[1] + b[4], 180, b[4]]]) for (let k = 0; k <= 8; k++) { const t = (a + 90 * k / 8) * Math.PI / 180; P.push([cx + Math.cos(t) * r, cy + Math.sin(t) * r]); }
    const g = new THREE.ExtrudeGeometry(new THREE.Shape(P.map(p => new THREE.Vector2(...p))), { depth: z1 - z0, bevelEnabled: false }), c = new THREE.Color(f.k), u = { c: { value: new THREE.Vector3(...c.clone().convertLinearToSRGB().toArray()) }, a: { value: 0 }, h: { value: z1 - z0 } };
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, toneMapped: false, vertexShader: 'varying float z; varying vec3 n; void main(){ z=position.z; n=normal; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'uniform vec3 c; uniform float a,h; varying float z; varying vec3 n; void main(){ float e=max(smoothstep(.34,.0,z),smoothstep(h-.34,h,z)); gl_FragColor=vec4(mix(c,vec3(1.),e*.35),a*(abs(n.z)>.5?.42:.46+.46*e)); }' }));
    m.position.z = z0; m.renderOrder = 8; m.visible = false; m.userData.i = i; W.add(m); f.mesh = m; f.z = ext.lv[i];
  });

  // cloud layer for the fly-in
  const N = touch ? 150 : 230, q = new THREE.InstancedBufferGeometry(); q.index = new THREE.PlaneGeometry(1, 1).index; q.setAttribute('position', new THREE.PlaneGeometry(1, 1).attributes.position); q.setAttribute('uv', new THREE.PlaneGeometry(1, 1).attributes.uv);
  const cl = []; for (let i = 0; i < N; i++) { const a = rnd() * 6.283, d = 40 + rnd() ** .62 * 1500; cl.push({ x: Math.cos(a) * d, y: Math.sin(a) * d - 260, z: 186 + rnd() * 34 + d * .012, s: 120 + rnd() * 150 + d * .16, t: rnd() * 4 | 0, f: rnd() < .5 ? -1 : 1 }); }
  const ia = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4), ib = new THREE.InstancedBufferAttribute(new Float32Array(N * 2), 2); q.setAttribute('ps', ia); q.setAttribute('tf', ib); q.instanceCount = N;
  const cm = new THREE.Mesh(q, new THREE.ShaderMaterial({ uniforms: { t: { value: clouds }, o: { value: 1 }, sky: U.sky }, transparent: true, depthWrite: false, vertexShader: 'attribute vec4 ps; attribute vec2 tf; varying vec2 vu; varying float d,vy; varying vec3 wp; void main(){ vy=uv.y; vec3 c=(modelMatrix*vec4(ps.xyz,1.)).xyz; vec3 R=vec3(viewMatrix[0].x,viewMatrix[1].x,viewMatrix[2].x),Uu=vec3(viewMatrix[0].y,viewMatrix[1].y,viewMatrix[2].y); Uu=normalize(mix(Uu,vec3(0.,1.,0.),.5)); wp=c+(R*position.x*tf.y*2.+Uu*position.y)*ps.w*.62; vu=(vec2(mod(tf.x,2.),floor(tf.x/2.))+uv*.985+.0075)*.5; vec4 m=viewMatrix*vec4(wp,1.); d=-m.z; gl_Position=projectionMatrix*m; }',
    fragmentShader: `uniform sampler2D t; uniform float o; varying vec2 vu; varying float d,vy; varying vec3 wp; ${SKY} void main(){ vec4 c=texture2D(t,vu); float a=c.a*smoothstep(6.,70.,d)*smoothstep(.16,.46,vy)*o; vec3 k=c.rgb*1.25; vec3 v=normalize(wp-cameraPosition); k=mix(k,skyc(normalize(vec3(v.x,.03,v.z))),smoothstep(300.,1900.,d)*.85); gl_FragColor=vec4(k,a); ${TM} }` }));
  cm.frustumCulled = false; cm.renderOrder = 20; W.add(cm);
  const base = new THREE.Mesh(new THREE.CircleGeometry(5200, 48), new THREE.ShaderMaterial({ uniforms: { o: { value: 1 }, sky: U.sky, waves: U.waves }, transparent: true, depthWrite: false, vertexShader: wv, fragmentShader: `uniform float o; uniform sampler2D waves; varying vec3 wp; ${SKY} void main(){ vec3 v=wp-cameraPosition; float d=length(v); float n=texture2D(waves,wp.xz*.0011).x+.5*texture2D(waves,wp.zx*.0037).y; vec3 k=mix(vec3(.20,.17,.29),vec3(.52,.31,.30),clamp(n-.25,0.,1.)); k=mix(k,skyc(normalize(vec3(v.x,.004,v.z))),smoothstep(250.,2600.,d)); gl_FragColor=vec4(k,o); ${TM} }` })); base.position.z = 176; base.renderOrder = 19; W.add(base);
  X.clouds = { on(v) { cm.visible = base.visible = v; }, set(o) { cm.material.uniforms.o.value = o; base.material.uniforms.o.value = o; }, sort() { const p = cam.position; cl.forEach(c => c.d = (c.x - p.x) ** 2 + (c.y + p.z) ** 2 + (c.z - p.y) ** 2); cl.sort((a, b) => b.d - a.d); cl.forEach((c, i) => { ia.setXYZW(i, c.x, c.y, c.z, c.s); ib.setXY(i, c.t, c.f); }); ia.needsUpdate = ib.needsUpdate = true; } };

  // floor plans
  X.veil = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), new THREE.MeshBasicMaterial({ color: 0x17110e, transparent: true, opacity: 0, depthTest: false, depthWrite: false, fog: false, toneMapped: false })); X.veil.renderOrder = 30; X.veil.visible = false; W.add(X.veil);
  X.plan = new THREE.Mesh(new THREE.PlaneGeometry(PLAN.w, PLAN.h), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthTest: false, depthWrite: false, fog: false, toneMapped: false })); X.plan.renderOrder = 31; X.plan.visible = false; W.add(X.plan);
}
const X = {};

// ------------------------------------------------------------------ camera and states
const orb = { az: -122, el: 6.5, d: 60, taz: -122, tel: 6.5, td: 60, t: V(.75, -4, 9.4) };
const S = { st: 'load', floor: -1, hov: -1, sel: -1, unit: null, uh: null, top: 0, tz: 8 };   // top: 0 = orbit, 1 = straight above the plan
let units = {}, tween = null, planTex = {}, uo = [];
const fitD = () => { const a = vw / vh; return clamp(54 / Math.min(1, a * .92), 54, 124); };
function orbPose(o, p) { const a = o.az * Math.PI / 180, e = o.el * Math.PI / 180, d = o.d * fitD() / 60; p.pos.set(o.t.x + Math.cos(a) * Math.cos(e) * d, o.t.y + Math.sin(e) * d, o.t.z - Math.sin(a) * Math.cos(e) * d); p.quat.setFromRotationMatrix(m4.lookAt(p.pos, o.t, up)); return p; }
const m4 = new THREE.Matrix4(), up = new THREE.Vector3(0, 1, 0), pose = () => ({ pos: new THREE.Vector3(), quat: new THREE.Quaternion() }), p0 = pose(), p1 = pose(), E = new THREE.Euler();
const topView = { x: PLAN.x, y: PLAN.y, d: 60 };
function topFit(r) { // fit a rectangle of the plan into the free part of the screen
  const w = r[2] - r[0], h = r[3] - r[1], sm = vw <= 820, L = 16, Rr = sm ? 16 : 250, Tt = sm ? 148 : 76, Bb = sm ? 100 : 40, aw = vw - L - Rr, ah = vh - Tt - Bb, W_ = portrait ? h : w, H_ = portrait ? w : h, mpp = Math.max(W_ / aw, H_ / ah), d = mpp * vh / 2 / Math.tan(cam.fov * Math.PI / 360);
  let ox = (Rr - L) / 2 * mpp, oy = (Tt - Bb) / 2 * mpp; const cx = (r[0] + r[2]) / 2, cy = (r[1] + r[3]) / 2; return portrait ? { x: cx + oy, y: cy - ox, d } : { x: cx + ox, y: cy + oy, d };
}
function topPose(p) { p.pos.copy(V(topView.x, topView.y, S.tz + topView.d)); E.set(-Math.PI / 2, 0, portrait ? -Math.PI / 2 : 0, 'YXZ'); p.quat.setFromEuler(E); return p; }
function run(ms, f, done) { if (tween) tween.dead = true; const t0 = performance.now(), me = tween = { dead: false }; if (calm) ms = Math.min(ms, 200); me.step = now => { const t = Math.min(1, (now - t0) / ms); f(ease(t), t); dirty = 3; if (t === 1) { if (tween === me) tween = null; done && done(); } }; }
function state(s) { S.st = s; document.body.dataset.state = s; document.body.classList.toggle('unit-open', s === 'unit'); $('back').hidden = !['floor', 'unit', 'tour'].includes(s); $('backt').textContent = s === 'floor' ? 'К дому' : s === 'unit' ? `${S.floor + 1} этаж` : 'К планировке'; dirty = 5; }
let quiet = false; const hash = h => { quiet = true; try { history.replaceState(null, '', h ? '#' + h : location.pathname + location.search); } catch { } setTimeout(() => quiet = false, 50); };

function intro() {
  state('intro'); X.clouds.on(true); X.clouds.set(1); const P = new THREE.CatmullRomCurve3([V(330, -560, 296), V(170, -470, 268), V(40, -330, 226), V(-20, -205, 140), V(-42, -105, 48)], false, 'centripetal'), L = new THREE.CatmullRomCurve3([V(-900, -900, 200), V(-600, -520, 205), V(-160, -60, 120), V(-10, 0, 40), orb.t.clone()], false, 'centripetal'), end = orbPose(orb, pose()), lk = new THREE.Vector3(); let n = 0;
  run(11500, (e, t) => {
    const k = t < .5 ? 2 * t * t * .86 + t * .14 : 1 - ((-2 * t + 2) ** 2 / 2) * .86 - (1 - t) * .14; P.getPoint(Math.min(1, k * 1.0), cam.position); L.getPoint(k, lk); cam.quaternion.setFromRotationMatrix(m4.lookAt(cam.position, lk, up));
    const f = smooth(.72, 1, k); cam.position.lerp(end.pos, f); cam.quaternion.slerp(end.quat, f); const z = cam.position.y, th = z > 192 ? smooth(222, 194, z) : smooth(78, 128, z); $('mist').style.opacity = th * .97; if (z < 183) X.clouds.on(false); else if (n++ % 6 === 0) X.clouds.sort();
  }, house);
}
function house() { $('mist').style.opacity = 0; X.clouds.on(false); S.top = 0; state('house'); hash(''); $('ht').textContent = 'Выберите этаж'; $('hp').textContent = touch ? 'Поверните дом и нажмите на этаж' : 'Поверните дом мышью и наведите на этаж'; }

async function openFloor(i) {
  if (tween && S.st === 'intro') return; const from = S.st, z0 = S.tz, f = FLOORS[i]; hoverFloor(-1); select(-1); $('unit').hidden = true; S.floor = i; $('labels').innerHTML = '';
  const tx = planTex[f.type] || (planTex[f.type] = tex(`plan_${f.type}.webp`)); state('floor'); hash('floor-' + (i + 1)); marks(); $('ht').textContent = f.n; $('hp').textContent = f.type === 'gnd' ? 'Выберите пространство' : 'Выберите квартиру';
  X.pool.visible = false; Object.assign(p0.pos, cam.position); p0.quat.copy(cam.quaternion); S.tz = f.z; Object.assign(topView, topFit([-15.5, -10.2, 17, 7.2])); topPose(p1); const c0 = from === 'house' ? 19 : clip.constant, c1 = f.z + (i === 0 ? 3.4 : 2.98), pl = X.plan.material, o0 = X.veil.visible ? X.veil.material.opacity : 0; uo.forEach(m => W.remove(m)); uo = [];
  const t = await tx; if (S.floor !== i || S.st !== 'floor') return; X.veil.visible = X.plan.visible = true; X.plan.position.set(PLAN.x, PLAN.y, f.z + .1); X.veil.position.z = f.z + .05; if (pl.map !== t) { const h = !pl.map; pl.map = t; if (h) pl.needsUpdate = true; if (from === 'floor') pl.opacity = 0; }
  const p_ = pl.opacity;
  run(from === 'house' ? 2300 : 900, (e, q) => { cam.position.lerpVectors(p0.pos, p1.pos, e); cam.quaternion.slerpQuaternions(p0.quat, p1.quat, smooth(0, .92, e)); clip.constant = mixn(c0, c1, smooth(0, .7, q)); pl.opacity = Math.max(p_, smooth(.62, .95, q)); X.veil.material.opacity = mixn(o0, .62, smooth(.5, 1, q)); }, () => { S.top = 1; overlays(i); });
}
function overlays(i) {
  const f = FLOORS[i], k = PLAN.cam / (PLAN.cam - 2.96), px = x => PLAN.x + (x - PLAN.x) * k, py = y => PLAN.y + (y - PLAN.y) * k; $('labels').innerHTML = '';
  for (const id of f.units) {
    const u = UNITS[id], [a, b, c, d] = u.rect, ring = (u.poly || [[a, b], [c, b], [c, d], [a, d]]).map(p => new THREE.Vector2(px(p[0]), py(p[1]))), s = new THREE.Shape(ring);
    const m = new THREE.Mesh(new THREE.ShapeGeometry(s), new THREE.MeshBasicMaterial({ color: new THREE.Color(u.k).offsetHSL(0, .2, -.13), transparent: true, opacity: 0, depthTest: false, depthWrite: false, fog: false, toneMapped: false })); m.position.z = f.z + .12; m.renderOrder = 32; m.userData = { id, o: .22 }; const ln = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(ring.map(p => new THREE.Vector3(p.x, p.y, 0))), new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthTest: false, fog: false, toneMapped: false })); ln.renderOrder = 33; m.add(ln); W.add(m); uo.push(m);
    const D = units[u.src || id], b_ = el('button'); b_.type = 'button'; b_.style.setProperty('--k', u.k); const q = el('b'); q.textContent = D.t.replace('Пентхаус, 3 комнаты', 'Пентхаус, 3 комн.'); b_.append(q, document.createTextNode(num(D.s))); b_.onpointerenter = () => hoverUnit(id); b_.onpointerleave = () => hoverUnit(null); b_.onfocus = () => hoverUnit(id); b_.onclick = () => openUnit(i, id); $('labels').append(b_); m.userData.b = b_; m.userData.c = V((px(a) + px(c)) / 2, (py(b) + py(d)) / 2 + (id === 'A' ? .3 : 0), f.z);
  } dirty = 5; place();
}
const tmp = new THREE.Vector3(); function place() { cam.updateMatrixWorld(); for (const m of uo) { tmp.copy(m.userData.c).project(cam); const b = m.userData.b; b.style.transform = `translate(${((tmp.x * .5 + .5) * vw).toFixed(1)}px,${((-tmp.y * .5 + .5) * vh).toFixed(1)}px) translate(-50%,-50%)`; } }
function hoverUnit(id) { if (S.uh === id) return; S.uh = id; for (const m of uo) m.userData.b.classList.toggle('on', m.userData.id === id); $('gl').style.cursor = id ? 'pointer' : ''; dirty = 40; }

function openUnit(i, id) {
  const u = UNITS[id], src = u.src || id, D = units[src]; S.unit = id; S.floor = i; hoverUnit(null); state('unit'); hash(`unit-${i + 1}-${id.toLowerCase()}`); $('labels').innerHTML = '';
  const show = () => {
    $('unit').hidden = false; $('unit').style.setProperty('--c', u.k); $('uf').textContent = `${i + 1} этаж`; $('ut').textContent = D.t; $('us').textContent = num(D.s) + (D.out ? `, терраса ${num(D.out[1])}` : ''); $('start').textContent = 'Войти в 3D-тур';
    $('rooms').innerHTML = ''; for (const [n, s] of [...D.r, ...(D.out ? [D.out] : [])]) { const l = el('li'), b = el('b'); b.textContent = num(s); l.append(n, b); $('rooms').append(l); } $('note').textContent = 'Проект вымышленный: дом и планировки созданы для этой презентации.';
    const bx = $('dollbox'), im = bx.querySelector('img'); bx.style.setProperty('--ar', D.doll.w / D.doll.h); bx.classList.toggle('mx', !!u.mx); im.src = A + `doll_${src}.webp`; bx.style.animation = 'none'; bx.offsetWidth; bx.style.animation = '';
    $('dots').innerHTML = ''; D.pts.forEach((p, k) => { const b = el('button', '', '<i></i>'), s = el('span'); s.textContent = p[0]; b.type = 'button'; b.setAttribute('aria-label', 'Тур: ' + p[0]); b.append(s); const [x, y] = D.doll.pts[k]; b.style.left = (u.mx ? 1 - x : x) * 100 + '%'; b.style.top = y * 100 + '%'; b.onclick = () => openTour(k); $('dots').append(b); });
  };
  if (S.top && uo.length) { const a = { ...topView }, b = topFit(u.rect); run(750, e => { topView.x = mixn(a.x, b.x, e); topView.y = mixn(a.y, b.y, e); topView.d = mixn(a.d, b.d, e); topPose(p1); cam.position.copy(p1.pos); cam.quaternion.copy(p1.quat); }, show); } else show();
  preload(src, 0)?.catch(() => { });
}
function back() {
  if (S.st === 'tour') { closeTour(); $('unit').hidden = true; openUnit(S.floor, S.unit); }
  else if (S.st === 'unit') openFloor(S.floor);
  else if (S.st === 'floor') { state('house'); hash(''); $('labels').innerHTML = ''; uo.forEach(m => W.remove(m)); uo = []; Object.assign(p0.pos, cam.position); p0.quat.copy(cam.quaternion); const c0 = clip.constant, v0 = X.veil.material.opacity; orbPose(orb, p1); S.top = 0; run(1900, (e, q) => { cam.position.lerpVectors(p0.pos, p1.pos, e); cam.quaternion.slerpQuaternions(p0.quat, p1.quat, e); clip.constant = mixn(c0, 19, smooth(.2, .9, q)); X.plan.material.opacity = 1 - smooth(0, .3, q); X.veil.material.opacity = v0 * (1 - smooth(0, .5, q)); }, () => { X.plan.visible = X.veil.visible = false; X.pool.visible = true; clip.constant = 1e4; house(); }); }
}

// ------------------------------------------------------------------ 360 tour
const T = { scene: new THREE.Scene(), g: new THREE.Group(), cam: new THREE.PerspectiveCamera(75, 1, .02, 200), yaw: 0, pitch: 0, vy: 0, vp: 0, fov: 75, i: 0, cache: new Map(), cur: null, busy: false, idle: 0 };
T.g.rotation.x = -Math.PI / 2; T.scene.add(T.g);
function preload(src, i) {
  const k = src + i; if (T.cache.has(k)) return T.cache.get(k); const pt = units[src].pts[i]; if (!pt) return null;
  const pr_ = Promise.all([tex(`p_${k}.jpg`, { raw: true, nomip: true, rep: true }), bin(`d_${k}`)]).then(([t, b]) => {
    const Wn = 192, H = 96, d = new Uint16Array(b), g = new THREE.BufferGeometry(), p = new Float32Array((Wn + 1) * (H + 1) * 3), ix = []; let n = 0;
    for (let j = 0; j <= H; j++) for (let c = 0; c <= Wn; c++) { const e = Math.PI / 2 - Math.PI * j / H, a = 2 * Math.PI * (c / Wn - .5), r = d[j * Wn + c % Wn] / 1000; p[n++] = Math.sin(a) * Math.cos(e) * r; p[n++] = Math.cos(a) * Math.cos(e) * r; p[n++] = Math.sin(e) * r; if (j < H && c < Wn) { const q = j * (Wn + 1) + c; ix.push(q, q + 1, q + Wn + 1, q + 1, q + Wn + 2, q + Wn + 1); } }
    g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setIndex(ix);
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: { t: { value: t }, a: { value: 1 } }, transparent: true, side: THREE.DoubleSide, toneMapped: false, vertexShader: 'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'uniform sampler2D t; uniform float a; varying vec3 d; void main(){ vec3 n=normalize(d); gl_FragColor=vec4(texture2D(t,vec2(.5+atan(n.x,n.y)*.15915494,.5+asin(n.z)*.31830989)).rgb,a); }' }));
    m.position.set(pt[1], pt[2], 1.55); m.frustumCulled = false; m.onBeforeRender = r => r.clearDepth(); m.userData.d = d; return m;
  }).catch(e => { T.cache.delete(k); throw e; });
  T.cache.set(k, pr_); if (T.cache.size > 7) for (const [q, v] of T.cache) if (!q.startsWith(src)) { T.cache.delete(q); v.then(m => { m.geometry.dispose(); m.material.uniforms.t.value.dispose(); }).catch(() => { }); } return pr_;
}
async function openTour(i) {
  const u = UNITS[S.unit], src = u.src || S.unit, D = units[src]; T.src = src; T.mx = !!u.mx; T.g.scale.x = T.mx ? -1 : 1; state('tour'); $('tour').hidden = false; $('unit').hidden = true; $('wait').hidden = false; T.cur = null;
  $('chips').innerHTML = ''; $('spots').innerHTML = ''; D.pts.forEach((p, k) => { const c = el('button'); c.type = 'button'; c.textContent = p[0]; c.onclick = () => walk(k); $('chips').append(c); const s = el('button', '', '<i></i>'), t = el('span'); t.textContent = p[0]; s.type = 'button'; s.tabIndex = -1; s.append(t); s.onclick = () => walk(k); s.style.visibility = 'hidden'; $('spots').append(s); });
  // mini map: a crop of the floor plan
  const [a, b, c, d] = u.rect, mp = $('map'), mi = $('mapi'), rw = c - a + .8, rh = d - b + .8; mp.style.setProperty('--ar', rw / rh); T.map = { x0: a - .4, y1: d + .4, rw, rh }; mi.style.backgroundImage = `url(${A}plan_${FLOORS[S.floor].type}.webp)`; mi.style.backgroundSize = `${PLAN.w / rw * 100}% ${PLAN.h / rh * 100}%`; const l = PLAN.x - PLAN.w / 2, t_ = PLAN.y + PLAN.h / 2; mi.style.backgroundPosition = `${(a - .4 - l) / (PLAN.w - rw) * 100}% ${(t_ - d - .4) / (PLAN.h - rh) * 100}%`;
  try { const m = await preload(src, i); if (S.st !== 'tour') return; T.g.clear(); T.g.add(m); m.material.uniforms.a.value = 1; m.renderOrder = 0; T.cur = m; T.i = i; T.cam.position.copy(world(m.position)); T.yaw = D.pts[i][3] * (T.mx ? -1 : 1); T.pitch = -6; T.vy = calm ? 0 : .05; T.fov = vw < vh ? 82 : 74; arrived(); } catch (e) { fail('Не удалось загрузить панораму. Проверьте соединение и откройте тур ещё раз.'); } $('wait').hidden = true;
}
const world = p => V(p.x * (T.mx ? -1 : 1), p.y, p.z);
function arrived() { hash(`tour-${S.floor + 1}-${S.unit.toLowerCase()}-${T.i + 1}`); [...$('chips').children].forEach((c, k) => { c.setAttribute('aria-pressed', k === T.i); if (k === T.i && vw <= 820) c.scrollIntoView({ block: 'nearest', inline: 'center' }); }); T.busy = false; dirty = 9; const n = units[T.src].pts.length; (async () => { for (let k = 1; k < n; k++) { if (S.st !== 'tour') return; try { await preload(T.src, (T.i + k) % n); } catch { } } })(); }
async function walk(k) {
  if (T.busy || k === T.i || !T.cur) return; T.busy = true; const w = setTimeout(() => $('wait').hidden = false, 250); let m; try { m = await preload(T.src, k); } catch { clearTimeout(w); $('wait').hidden = true; T.busy = false; return; } clearTimeout(w); $('wait').hidden = true; if (S.st !== 'tour') return;
  const o = T.cur, a = world(o.position), b = world(m.position), y0 = T.yaw; o.renderOrder = 0; m.renderOrder = 1; m.material.uniforms.a.value = 0; T.g.add(m); T.vy = 0; const dist = a.distanceTo(b), far = dist > 6.5, y1 = units[T.src].pts[k][3] * (T.mx ? -1 : 1), dy = ((y1 - y0 + 540) % 360) - 180;
  run(clamp(500 + dist * 190, 900, 1900), (e, t) => { if (far) T.cam.position.copy(t < .5 ? a : b); else T.cam.position.lerpVectors(a, b, e); m.material.uniforms.a.value = smooth(.2, .8, t); T.yaw = y0 + dy * e; }, () => { T.g.remove(o); T.cur = m; T.i = k; m.renderOrder = 0; arrived(); });
}
function closeTour() { if (tween) { tween.dead = true; tween = null; } T.busy = false; T.cur = null; T.g.clear(); $('tour').hidden = true; $('spots').innerHTML = ''; }
const fw = new THREE.Vector3(); function tourFrame() {
  T.pitch = clamp(T.pitch, -75, 75); const y = T.yaw * Math.PI / 180, p = T.pitch * Math.PI / 180; T.cam.fov = T.fov; T.cam.aspect = vw / vh; T.cam.updateProjectionMatrix(); E.set(p, -y, 0, 'YXZ'); T.cam.quaternion.setFromEuler(E); T.cam.updateMatrixWorld();
  if (!T.cur) return; const D = units[T.src], c = T.cur.position, d = T.cur.userData.d; [...$('spots').children].forEach((s, k) => {
    const q = D.pts[k], dx = q[1] - c.x, dy = q[2] - c.y, r = Math.hypot(dx, dy); let on = !T.busy && k !== T.i; if (on) { const a = Math.atan2(dx, dy), col = Math.round((a / 6.28319 + .5) * 192) % 192; on = [43, 45, 47].some(j => d[j * 192 + col] / 1000 > r - .5); }
    if (on) { tmp.copy(world({ x: q[1], y: q[2], z: .05 })); T.cam.getWorldDirection(fw); on = tmp.clone().sub(T.cam.position).dot(fw) > .2; tmp.project(T.cam); } s.style.visibility = on ? '' : 'hidden'; if (on) s.style.transform = `translate(${((tmp.x * .5 + .5) * vw).toFixed(1)}px,${((-tmp.y * .5 + .5) * vh).toFixed(1)}px) translate(-50%,-50%) scale(${clamp(3.4 / r, .62, 1.15).toFixed(2)})`;
  });
  const M = T.map, x = T.cam.position.x, yy = -T.cam.position.z, k = $('cone').style; k.left = (x - M.x0) / M.rw * 100 + '%'; k.top = (M.y1 - yy) / M.rh * 100 + '%'; k.transform = `rotate(${T.yaw}deg)`;
}

// ------------------------------------------------------------------ input
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), ptr = new Map(); let moved = 0, pinch = 0, lastX = 0, lastY = 0, tapStart = 0;
const pick = (e, list) => { ndc.set(e.clientX / vw * 2 - 1, 1 - e.clientY / vh * 2); ray.setFromCamera(ndc, cam); const v = list.map(m => m.visible); list.forEach(m => m.visible = true); const h = ray.intersectObjects(list, false)[0]; list.forEach((m, i) => m.visible = v[i]); return h && h.object; };
function hoverFloor(i) { if (S.hov === i) return; S.hov = i; marks(); $('gl').style.cursor = i >= 0 ? 'pointer' : ''; dirty = 40; }
function select(i) { S.sel = i; $('open').hidden = i < 0; if (i >= 0) { $('open').style.setProperty('--k', FLOORS[i].k); $('open').firstElementChild.textContent = `${i + 1} этаж`; } marks(); dirty = 40; }
function marks() { document.querySelectorAll('#floors button').forEach(b => { const i = +b.dataset.i; b.classList.toggle('on', i === S.hov || i === S.sel || (S.st === 'floor' && i === S.floor)); }); }
const gl = $('gl');
gl.addEventListener('pointerdown', e => { try { gl.setPointerCapture(e.pointerId); } catch { } ptr.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; lastX = e.clientX; lastY = e.clientY; tapStart = e.timeStamp; T.vy = T.vp = 0; if (ptr.size === 2) { const [a, b] = [...ptr.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); } });
gl.addEventListener('pointermove', e => {
  if (ptr.has(e.pointerId)) {
    ptr.set(e.pointerId, [e.clientX, e.clientY]); if (ptr.size === 2) { const [a, b] = [...ptr.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); zoom(pinch / d); pinch = d; moved = 99; return; }
    const dx = e.clientX - lastX, dy = e.clientY - lastY; lastX = e.clientX; lastY = e.clientY; moved += Math.abs(dx) + Math.abs(dy);
    if (S.st === 'house') { orb.taz -= dx * .22; orb.tel = clamp(orb.tel + dy * .14, 2.5, 62); if (moved > 6) hoverFloor(-1); }
    if (S.st === 'tour') { const k = T.fov / vh * 1.05; T.yaw -= dx * k; T.pitch += dy * k; T.vy = -dx * k * .6; T.vp = dy * k * .6; } dirty = 9;
  } else if (e.pointerType === 'mouse') { if (S.st === 'house' && !tween) { const o = pick(e, FLOORS.map(f => f.mesh)); hoverFloor(o ? o.userData.i : -1); } if (S.st === 'floor' && uo.length) { const o = pick(e, uo); hoverUnit(o ? o.userData.id : null); } }
});
const upf = e => {
  if (!ptr.delete(e.pointerId) || e.type !== 'pointerup' || moved > 9 || tween) return;
  if (S.st === 'house') { const o = pick(e, FLOORS.map(f => f.mesh)), i = o ? o.userData.i : -1; if (e.pointerType === 'mouse' ? i >= 0 : i >= 0 && i === S.sel) openFloor(i); else select(i); }
  else if (S.st === 'floor') { const o = pick(e, uo); if (o) openUnit(S.floor, o.userData.id); }
};
gl.addEventListener('pointerup', upf); gl.addEventListener('pointercancel', upf); gl.addEventListener('pointerleave', () => { if (!ptr.size) { hoverFloor(-1); if (S.st === 'floor') hoverUnit(null); } });
const zoom = k => { if (S.st === 'house') orb.td = clamp(orb.td * k, 30, 96); if (S.st === 'tour') T.fov = clamp(T.fov * k, 38, 95); dirty = 9; };
gl.addEventListener('wheel', e => { e.preventDefault(); zoom(Math.exp(clamp(e.deltaY, -120, 120) * .0011)); }, { passive: false });
addEventListener('keydown', e => { if (e.key === 'Escape' && !$('back').hidden && !tween) back(); const k = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key]; if (!k || e.target.closest?.('#floors,#unit')) return; if (S.st === 'tour') { T.yaw += k[0] * 8; T.pitch += k[1] * 6; } else if (S.st === 'house') { orb.taz += k[0] * 9; orb.tel = clamp(orb.tel + k[1] * 5, 2.5, 62); } dirty = 9; });
$('back').onclick = () => { if (!tween) back(); }; $('start').onclick = () => openTour(0); $('open').lastElementChild.onclick = () => openFloor(S.sel); $('skip').onclick = () => { if (tween) { tween.dead = true; tween = null; } orbPose(orb, p1); cam.position.copy(p1.pos); cam.quaternion.copy(p1.quat); house(); };
$('full').onclick = async () => { try { document.fullscreenElement ? await document.exitFullscreen() : await document.documentElement.requestFullscreen(); } catch { $('full').hidden = true; } };
[...FLOORS.keys()].reverse().forEach(i => { const f = FLOORS[i], b = el('button', '', `<b>${i + 1}</b><span>${f.n.replace(' этаж', '<br>этаж').replace('<br>', innerWidth > 820 ? ' ' : '<br>')}<small>${f.s}</small></span>`); b.type = 'button'; b.dataset.i = i; b.style.setProperty('--k', f.k); b.onpointerenter = e => { if (e.pointerType === 'mouse' && S.st === 'house') hoverFloor(i); }; b.onpointerleave = () => hoverFloor(-1); b.onfocus = () => S.st === 'house' && b.matches(':focus-visible') && hoverFloor(i); b.onclick = () => { if (!tween && !(S.st === 'floor' && S.floor === i)) openFloor(i); }; $('floors').append(b); });

function size() { vw = innerWidth; vh = innerHeight; const p = portrait; portrait = vw / vh < .85; R.setPixelRatio(pr); R.setSize(vw, vh, false); cam.aspect = vw / vh; cam.updateProjectionMatrix(); dirty = 9; if (S.st === 'floor' && S.top) { Object.assign(topView, topFit([-15.5, -10.2, 17, 7.2])); topPose(p1); cam.position.copy(p1.pos); cam.quaternion.copy(p1.quat); cam.updateMatrixWorld(); place(); } }
addEventListener('resize', size);

// ------------------------------------------------------------------ loop
let last = 0, slow = 0;
function frame(now) {
  requestAnimationFrame(frame); const dt = Math.min(.05, (now - last) / 1000); last = now; if (document.hidden) return; if (tween) tween.step(now);
  if (S.st === 'tour') { if (!ptr.size && !tween) { if (Math.abs(T.vy) + Math.abs(T.vp) > .003) { T.yaw += T.vy; T.pitch += T.vp; if (T.vy !== .05) { T.vy *= .92; T.vp *= .92; } dirty = 3; } } if (dirty-- > 0) { tourFrame(); R.render(T.scene, T.cam); } return; }
  if (S.st === 'unit' && !$('unit').hidden) return;
  if (S.st === 'house' && !tween) { if (!calm && !ptr.size && S.hov < 0 && S.sel < 0) orb.taz += dt * .9; const k = 1 - Math.exp(-dt * 7); orb.az += (orb.taz - orb.az) * k; orb.el += (orb.tel - orb.el) * k; orb.d += (orb.td - orb.d) * k; orbPose(orb, p1); cam.position.copy(p1.pos); cam.quaternion.copy(p1.quat); dirty = 3; }
  for (const f of FLOORS) { const u = f.mesh.material.uniforms.a, i = f.mesh.userData.i, t = S.st === 'house' && (i === S.hov || i === S.sel) ? 1 : 0; u.value += (t - u.value) * (1 - Math.exp(-dt * 11)); f.mesh.visible = u.value > .01; }
  for (const m of uo) { const t = m.userData.id === S.uh ? .58 : m.userData.o; m.material.opacity += (t - m.material.opacity) * (1 - Math.exp(-dt * 10)); m.children[0].material.opacity = m.userData.id === S.uh ? 1 : .45; }
  if (S.st === 'floor' && !tween && dirty-- <= 0) return;
  U.time.value += dt; R.render(scene, cam);
  if (S.st === 'house' && !tween) { slow = slow * .95 + (dt > .03 ? .05 : 0); if (slow > .8 && pr > 1) { pr = Math.max(1, pr - .35); slow = 0; size(); } }
}

// ------------------------------------------------------------------ start
async function route() {
  const h = location.hash.slice(1).split('-'), i = +h[1] - 1, id = (h[2] || '').toUpperCase(); if (!FLOORS[i]) return false;
  if (h[0] === 'floor') { orbPose(orb, p1); cam.position.copy(p1.pos); cam.quaternion.copy(p1.quat); S.st = 'house'; openFloor(i); return true; }
  if ((h[0] === 'unit' || h[0] === 'tour') && FLOORS[i].units.includes(id)) { X.clouds.on(false); if (S.st === 'tour') closeTour(); openUnit(i, id); if (h[0] === 'tour') openTour(clamp((+h[3] || 1) - 1, 0, units[UNITS[id].src || id].pts.length - 1)); return true; } return false;
}
addEventListener('hashchange', () => { if (!quiet) route(); });
size();
Promise.all([json('units.json').then(u => units = u), buildExterior(), document.fonts?.ready]).then(async () => {
  $('pct').textContent = 'Включаем свет'; document.querySelector('#bar i').style.width = '100%'; orbPose(orb, p1); cam.position.copy(p1.pos); cam.quaternion.copy(p1.quat); X.clouds.sort(); cam.updateMatrixWorld(); R.compile(scene, cam); R.render(scene, cam);
  X.clouds.on(false); if (!await route()) calm ? house() : intro(); $('load').classList.add('off'); requestAnimationFrame(frame); window.AMBRA = { S, T, orb, cam, X, R, step: frame };
}).catch(e => { console.error(e); fail('Дом не загрузился. Проверьте соединение и обновите страницу.'); });
