/* The free version of Home: the drawing.

   One world, measured in the page's own pixels. x runs right, y runs down the
   page and z away from the reader. The camera looks level at all times and the
   picture is shifted instead of tilted, as in a view camera, so uprights stay
   upright and whatever stands in the front plane moves with the page exactly:
   the rock and the words beside it are one thing. Scrolling is the only thing
   that lowers the camera.

   Everything is one kind of mark, a line whose width is the light that falls
   there. Thin lines on a dark ground are dusk; let them widen until they meet
   and the ground is paper, with what was dark left over as ink.

   The file is used twice. On the islands' own page it does all of this. The
   gate on Home loads it in a worker, where there is no page, and is given only
   what draws: so what is seen through the gate is this world and not a picture
   of it, and the last picture there is the first one here. */
(function () {
  "use strict";
  var here = typeof document !== "undefined";
  function islands(gl, D, cv) {
  var root = here && document.documentElement, holder = here && cv.parentNode, MANY = D.isles.length;
  var $ = function (q, el) { return (el || document).querySelector(q); }, $$ = function (q, el) { return [].slice.call((el || document).querySelectorAll(q)); };
  gl.getExtension("EXT_color_buffer_float"); gl.getExtension("OES_texture_float_linear");
  var still = here ? matchMedia("(prefers-reduced-motion:reduce)") : { matches: false };

  /* ------------------------------------------------------------ shaders */
  var HEAD = "#version 300 es\nprecision highp float;precision highp int;precision highp sampler2D;\n";
  var SHARED =
    "uniform vec2 size,off,win,wide,org;uniform float give,zoom,k,s0,time,SP,noon;uniform vec4 cam,lev;uniform vec4 box[8];uniform sampler2D N,C;uniform vec4 sun;uniform float veil,under,held;uniform int nb,nlab;uniform vec4 lab[" + MANY + "];uniform vec2 labY;uniform sampler2D LB;\n" +
    "float sat(float x){return clamp(x,0.,1.);}\n" +
    "float smooth2(float a,float b,float x){return smoothstep(a,b,x);}\n" +
    /* a world point to the screen: level camera, shifted plate */
    "vec4 put(vec3 P){float z=P.z-cam.z;vec2 q=vec2((off.x-org.x)*z+cam.w*(P.x-cam.x),(off.y-org.y)*z+cam.w*(P.y-cam.y));vec2 h=size/k;" +
    "return vec4(q.x/h.x*2.-z,z-q.y/h.y*2.,z*(90000.+30.)/(90000.-30.)-2.*90000.*30./(90000.-30.),z);}\n";
  var INK =
    "float vl(){if(held<.5)return veil;float y=(size.y-gl_FragCoord.y)/k+org.y+s0-lev.x;return smoothstep(-430.,-120.,y)*smoothstep(420.,120.,y);}\n" +
    /* how much cloud stands between the eye and a point */
    "float mist(vec3 P){if(held<.5&&under>=1.&&veil<=0.&&cam.y>lev.x+lev.y&&P.y>lev.x+lev.y)return 0.;if(held>.5&&cam.y>lev.x)return vl();float a=min(cam.y,P.y),b=max(cam.y,P.y),t=lev.x-lev.y,u=lev.x+lev.y;" +
    "float inn=max(0.,min(b,u)-max(a,t)),f=b-a<1.?step(t,a)*step(a,u):inn/(b-a);float l=length(P-vec3(cam.x,cam.y,cam.z)),m=1.-exp(-f*l/460.);m=max(m,vl()*(1.-exp(-l/620.)));return m;}\n" +
    "float day(float dy){return smoothstep(lev.z,lev.w,dy);}\n" +
    /* a family of lines at the whole numbers of q, each as wide as the light t;
       lod says how many to leave out, and they leave by thinning */
    "float ink(float q,float lod,float t){float l=floor(lod),f=lod-l,u=q*exp2(-l),n=floor(u+.5),g=max(length(vec2(dFdx(q),dFdy(q)))*exp2(-l),1e-5);" +
    "bool odd=abs(mod(n,2.))>.5;t=sat(t);float big=min(1.,t*(1.+f)),w=odd?2.*t-big:big;" +
    "float h=mix(-g*.5,.5+g*.5,w);return mix(sat((h-abs(u-n))/g+.5),t,smoothstep(.5,1.,g));}\n" +
    "float inkA(float q,float t){float g=length(vec2(dFdx(q),dFdy(q)));return ink(q,log2(max(SP*g,1e-6)),t);}\n" +
    /* where the words stand the drawing gives way to plain ground */
    /* the ruling stops short of the letters of a name, all the way round them */
    "float bare(vec2 p){float m=1.;if(p.y<labY.x||p.y>labY.y)return 1.;for(int i=0;i<nlab;i++){vec4 b=lab[i];vec2 u=(p-b.xy)/max(b.zw-b.xy,1.);if(u.x<=0.||u.y<=0.||u.x>=1.||u.y>=1.)continue;m=min(m,1.-textureLod(LB,vec2(u.x,(u.y+float(i))/" + MANY + ".),0.).a);}return mix(1.,m,give);}\n" +
    /* tight round the words, for the rock in front of them all */
    "float quiet(vec2 d){float m=1e4;for(int i=0;i<nb;i++){vec4 b=box[i];vec2 e=max(b.xy-d,d-b.zw);m=min(m,length(max(e,0.)));}return mix(1.,smoothstep(4.,58.,m),give);}\n" +
    "float quiet2(vec2 d){float m=1e4;for(int i=0;i<nb;i++){vec4 b=box[i];vec2 e=max(b.xy-d,d-b.zw);m=min(m,length(max(e,0.)));}return mix(1.,smoothstep(0.,190.*min(1.,win.x/1100.),m),give);}\n" +
    "float quiet3(vec2 d){float m=1e4;for(int i=0;i<nb;i++){vec4 b=box[i];vec2 e=max(b.xy-d,d-b.zw)*vec2(1.,1.6);m=min(m,length(max(e,0.)));}return mix(1.,smoothstep(-20.,520.*min(1.,win.x/1100.),m),give);}\n" +
    "const vec3 NIGHT=vec3(.043,.058,.168),INDIGO=vec3(.085,.09,.27),PLUM=vec3(.225,.135,.29),AMBER=vec3(.985,.70,.39),ROSE=vec3(.80,.47,.50),VIOLET=vec3(.42,.43,.74),MOON=vec3(.70,.75,.95),PAPER=vec3(.953,.957,.969),INKD=vec3(.086,.114,.28);\n" +
    /* the sky's own light and its two colours at a place on the screen: x light, then the caller mixes */
    /* rock that gives way to words shows the night behind it, never the sun itself */
    "float DISC=1.;\n" +
    "void sky(vec2 p,float dy,out float t,out vec3 dk,out vec3 lt){float d=day(dy);if(d>=.999){t=1.;dk=INKD;lt=PAPER;return;}" +
    "float zo=zoom,h=(off.y-p.y),e=h/win.y,sideways=(p.x-sun.x)/win.x,side=exp(-sideways*sideways*3.4);t=0.;dk=NIGHT;lt=VIOLET;" +
    "if(under<1.){float near=exp(-max(e,0.)*5.2),glow=near*side,side2=exp(-sideways*sideways*1.5);" +
    "float streak=smoothstep(.46,.78,texture(N,vec2(p.x*zo*.00023+time*.0008,h*zo*.0011+.2)).r*.62+texture(N,vec2(p.x*zo*.0007-time*.0012,h*zo*.0043)).g*.38);" +
    "t=min(.80,.05+.66*glow+.20*near*side2+streak*(.09+.55*glow+.20*near)*smoothstep(.62,.05,e)*mix(.35,1.,side2))*mix(.26,1.,quiet3(vec2(p.x,dy)));" +
    "dk=mix(mix(NIGHT,INDIGO,.55),PLUM,sat(near*.62+glow*.5));lt=mix(VIOLET,mix(ROSE,AMBER,sat(glow*1.5+streak*.3)),sat(near*1.35));}" +
    /* under the cloud it is night, and the first light comes up along the horizon with the scroll */
    "if(under>0.){float a=exp(-abs(e)*7.)*exp(-sideways*sideways*5.),first=sun.w*(.10*exp(-abs(e)*9.)+.75*a);" +
    "t=mix(t,.012+first,under);dk=mix(dk,mix(NIGHT,PLUM,sat(first*.8)),under);lt=mix(lt,mix(VIOLET,AMBER,sat(a*1.6)),under);}" +
    /* the sun: a disc and its rays, drawn by swelling the same ruled lines */
    "if(sun.w>0.){float q=mix(.12,1.,quiet2(vec2(p.x,dy)));t*=mix(1.,q,under);vec2 v=p-sun.xy;float r=length(v),up=smoothstep(3.,-3.,p.y-off.y),reach=exp(-max(r-sun.z,0.)/(sun.z*5.4));if(up*reach>.01){float an=atan(v.y,v.x),ray=.5+.5*sin(an*34.+sin(an*9.)*1.6);ray=mix(ray,.5+.5*sin(an*13.+1.),.35);" +
    "t=max(t,(reach*(.35+.6*ray)*.95)*up*sun.w*q);float disc=DISC*smoothstep(1.2,-1.2,r-sun.z)*up*smoothstep(0.,.12,sun.w);t=max(t,disc);lt=mix(lt,mix(AMBER,vec3(1.,.93,.78),disc),sat(reach*up*1.3)*sun.w);}}" +
    "if(nlab>0)t*=bare(p);t=mix(t,1.,d);dk=mix(dk,INKD,smoothstep(0.,.5,d));lt=mix(lt,PAPER,smoothstep(.05,.75,d));}\n" +
    "vec3 lay(float a,vec3 dk,vec3 lt){return mix(dk,lt,a);}\n" +
    "vec3 air(vec2 p,float t,vec3 dk,vec3 lt){return t>.995?lt:lay(ink(p.y/SP*k,0.,t),dk,lt);}\n" +
    /* inside the cloud: long lines that run round soft shapes, going up past the reader as they go down */
    "vec4 cloudy(vec2 p,float m){if(m*1.16<.02)return vec4(0.);float un=held<.5?under:smoothstep(-150.,200.,p.y+s0-lev.x),par=held<.5?.62:1.;vec2 d=vec2(p.x+time*5.,p.y+s0*par);vec4 a=texture(C,d/vec2(3600.,2700.)+.11),b=texture(C,(d*vec2(1.,1.2)+vec2(time*4.,held<.5?s0*.25:0.))/1300.+.53);" +
    "vec2 g=a.yz*vec2(1.,1.33)*.055+b.yz*.020;float h=a.x*.78+b.x*.30,lit=sat(dot(normalize(vec3(-g,1.)),normalize(vec3(.72,-.42,.42)))*1.05-.02),fold=exp(-a.w*7.);" +
    "float t=(.10+.80*lit*smoothstep(.10,.75,h)+.10*h)*mix(.35,1.,fold);t=mix(t,.05+t*.5,un);float q=(p.y+s0*par-h*330.)/SP*k*.92;" +
    "vec3 lt=mix(mix(VIOLET,mix(ROSE,AMBER,sat(lit*1.4-.2)),smoothstep(.22,.62,lit)),mix(VIOLET,MOON,lit*.7),un);float cv=smoothstep(0.,.10,m*1.16-(1.-sat(h*1.12))*.98-.02);t*=mix(.45,1.,smoothstep(0.,.30,m*1.16-(1.-sat(h*1.12))*.98));return vec4(mix(mix(mix(INDIGO,PLUM,.35),NIGHT,un*.7),lt,inkA(q,t)),cv);}\n";

  /* the noise and the cloud: each worked out once by the chip */
  var VQ = HEAD + "void main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);gl_Position=vec4(p,.9999,1.);}";
  var RND = "vec3 h3(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yxz+33.33);return fract((q.xxy+q.yzz)*q.zyx);}\n";
  var F_NOISE = HEAD + RND + "uniform vec2 size;out vec4 o;float vn(vec2 p,float f,float s){p*=f;vec2 i=floor(p),t=p-i;t=t*t*t*(t*(t*6.-15.)+10.);" +
    "float a=h3(mod(i,f)+s).x,b=h3(mod(i+vec2(1,0),f)+s).x,c=h3(mod(i+vec2(0,1),f)+s).x,d=h3(mod(i+vec2(1,1),f)+s).x;return mix(mix(a,b,t.x),mix(c,d,t.x),t.y);}" +
    "float fb(vec2 p,float f,float s){float v=0.,a=.5;for(int i=0;i<6;i++){v+=a*vn(p,f,s+float(i)*7.);f*=2.;a*=.5;}return v/.98;}" +
    "void main(){vec2 p=gl_FragCoord.xy/size;o=vec4(fb(p,4.,1.),fb(p,4.,41.),fb(p,8.,83.),vn(p,64.,5.));}";
  var F_CLOUD = HEAD + RND + "uniform vec2 size;out vec4 o;" +
    "float w(vec2 p,float f,float s){p*=f;vec2 i=floor(p),t=p-i;float d=9.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 c=vec2(x,y);vec3 r=h3(mod(i+c,f)+s);vec2 v=c+.15+.7*r.xy-t;d=min(d,dot(v,v)*(1.+1.1*r.z));}return d;}" +
    "float bump(float d,float r){return sqrt(max(0.,1.-d*r));}" +
    "void main(){vec2 p=gl_FragCoord.xy/size;vec2 q=p+.012*vec2(sin(p.y*12.566+1.),cos(p.x*12.566));" +
    "float a=bump(w(q,5.,3.),1.25),b=bump(w(q,11.,17.),1.2),c=bump(w(q,24.,31.),1.15),d=bump(w(q,52.,53.),1.1),e=bump(w(q,110.,71.),1.1);" +
    "float big=.5+.5*sin(p.x*6.2832+2.*sin(p.y*6.2832))*cos(p.y*6.2832+1.);" +
    "float h=a*(.45+.55*big)+.50*b*(.30+.70*a)+.20*c*(.2+.8*b)+.045*d*(.2+.8*c)+.010*e;o=vec4(h/1.7,a,b,1.);}";
  var F_SLOPE = HEAD + "uniform sampler2D A;uniform vec2 size;out vec4 o;float H(ivec2 p){ivec2 s=ivec2(size);return texelFetch(A,ivec2((p.x+s.x)%s.x,(p.y+s.y)%s.y),0).r;}" +
    "void main(){ivec2 p=ivec2(gl_FragCoord.xy);float h=H(p);vec2 g=vec2(H(p+ivec2(1,0))-H(p-ivec2(1,0)),H(p+ivec2(0,1))-H(p-ivec2(0,1)))*.5;" +
    /* how deep a place lies below what is round it: folds are dark */
    "float m=0.;for(int i=0;i<16;i++){float a=float(i)*2.3999632,r=2.+float(i)*2.1;m+=max(0.,H(p+ivec2(vec2(cos(a),sin(a))*r))-h);}o=vec4(h,g*size,m/16.);}";

  /* the sky, ruled across */
  var F_SKY = HEAD + SHARED + INK + "out vec4 o;void main(){vec2 p=vec2(gl_FragCoord.x,size.y-gl_FragCoord.y)/k+org;float dy=p.y+s0,t;vec3 dk,lt;sky(p,dy,t,dk,lt);" +
    "float H=(p.y-off.y)/cam.w,L=1e5;float up=lev.x-lev.y,dn=lev.x+lev.y;" +
    "if(cam.y>up&&cam.y<dn)L=H<0.?(cam.y-up)/max(-H,1e-4):(dn-cam.y)/max(H,1e-4);else if(cam.y<=up&&H>0.)L=(up-cam.y)/H>70000.?0.:2.*lev.y/H;else if(cam.y>=dn&&H<0.)L=2.*lev.y/-H;else L=0.;" +
    "float a=(1.-exp(-L/460.))*(1.-day(dy))*smoothstep(lev.x+lev.y+900.,lev.x+lev.y,cam.y);" +
    "a=max(a,vl());vec4 w=cloudy(p,a);o=vec4(mix(air(p,t,dk,lt),w.rgb,w.a),1.);}";

  /* the sea of cloud: seen from above, and its underside from below */
  var CLOUD = "uniform float roof;\nconst float TA=4000.,TB=1500.,BIG=350.,SML=62.;\n" +
    "void uvs(vec2 x,out vec2 a,out vec2 b){a=(x+vec2(time*6.,time*2.))/TA;b=(vec2(x.y,-x.x)+vec2(-time*4.,time*5.))/TB;}\n";
  var V_SEA = HEAD + SHARED + CLOUD + "in vec2 at;uniform float reach0,reach1;out vec3 P;out float hh;void main(){float z=reach0*pow(reach1/reach0,at.y),sx=mix(wide.x,wide.y,at.x);" +
    "vec2 x=vec2(cam.x+(sx-off.x)*z/cam.w,cam.z+z),a,b;uvs(x,a,b);float l=log2(z/900.)+1.;float h=textureLod(C,a,max(0.,l-1.)).r*BIG+textureLod(C,b,max(0.,l)).r*SML;hh=h;" +
    "P=vec3(x.x,roof>0.?lev.x+lev.y*.55+h*.75:lev.x-lev.y*.1-h,x.y);if(at.y>.9999)P.y=cam.y;gl_Position=put(P);}";
  var F_SEA = HEAD + SHARED + INK + CLOUD + "in vec3 P;in float hh;out vec4 o;void main(){vec2 p=vec2(gl_FragCoord.x,size.y-gl_FragCoord.y)/k+org;float dy=p.y+s0;" +
    "float m=roof>0.?max(vl(),.80*exp(-max(0.,cam.y-lev.x-lev.y)/260.)*exp(-(P.z-cam.z)/2600.)):max(mist(vec3(P.x,min(P.y,lev.x-lev.y),P.z)),vl());vec4 w=cloudy(p,m);if(w.a>.999){o=vec4(w.rgb,1.);return;}vec2 a,b;uvs(P.xz,a,b);" +
    "vec4 A=texture(C,a),B=texture(C,b);float h=A.r*BIG+B.r*SML;float z=P.z-cam.z;vec2 g=A.yz*BIG/TA+vec2(-B.z,B.y)*SML/TB*exp(-z/5200.);" +
    "float flat2=smoothstep(2500.,26000.,z);g*=mix(1.05,.34,flat2);vec3 n=normalize(vec3(-g.x,1.,-g.y));" +
    "vec3 L=normalize(vec3((sun.x-off.x)/cam.w*1.0,.20,1.));float nl=dot(n,L),lit=sat(nl*1.25+.16),rim=pow(sat(nl),3.);" +
    "float fold=exp(-A.w*8.5-B.w*2.);float t0;vec3 dk,lt;sky(p,dy,t0,dk,lt);vec3 sdk=dk,slt=lt;" +
    "float crest=smoothstep(.25,.85,h/BIG);float t,q;float under=smoothstep(-200.,260.,cam.y-lev.x);" +
    /* the lines run round each billow: its own height bends the ruling across the sea */
    "q=(P.z*.22+h*2.9*exp(-z/11000.)+P.x*.03)/16.;" +
    "if(roof>0.){t=(.10+.42*crest)*mix(.35,1.,fold)*exp(-z/4200.)+.02;dk=mix(NIGHT,INDIGO,.35);lt=mix(VIOLET,MOON,.2);}" +
    "else{float side=(p.x-sun.x)/win.x,sunny=exp(-side*side*1.6);t=(.13+.16*crest+.62*lit*mix(.45,1.,crest)*mix(.55,1.,sunny))*mix(.28,1.,fold);vec3 cool=mix(VIOLET,MOON,.12),warm=mix(ROSE,AMBER,sat(lit*1.3-.1));" +
    "lt=mix(cool,warm,smoothstep(.16,.62,lit*mix(.6,1.1,crest)*mix(.6,1.,sunny)));dk=mix(INDIGO,PLUM,.45*sat(t0));t*=mix(.16,1.,quiet2(vec2(p.x,dy)));if(nlab>0)t*=bare(p);}" +
    "float far=roof>0.?max(smoothstep(1500.,9000.,z),smoothstep(500.,1900.,cam.y-lev.x)):smoothstep(6000.,42000.,z);t=mix(t,roof>0.?t0:max(t0*.9,.1),roof>0.?far:far*.85);dk=mix(dk,sdk,far);lt=mix(lt,slt,far);" +
    "vec3 col=lay(inkA(q,t),dk,lt);if(far>.4)col=mix(col,air(p,t0,sdk,slt),smoothstep(.4,.95,far));o=vec4(mix(col,w.rgb,w.a),1.);}";

  /* rock. A column's cross section is a rough circle with its front cut flat:
     the section a geologist draws. Its half width at every level of the page
     comes from BED, one line of numbers to a pixel of the page. */
  var ROCK = "uniform sampler2D BED,CROWN;uniform float seed,cutd,yTop,yBot,yoff;uniform vec4 at,gap;\n" +   // at: x, z, turn, which; gap: x, y, half width, half height
    "vec4 bed(float y){float v=clamp(y-yoff,0.,float(textureSize(BED,0).x)-2.),i=floor(v);vec4 a=texelFetch(BED,ivec2(int(i),int(at.w)),0),b=texelFetch(BED,ivec2(int(i)+1,int(at.w)),0);return vec4(mix(a.xy,b.xy,v-i),a.zw);}\n" +
    /* the outline of an island, and how far its rim stands up or drops, all the way round */
    "vec2 crown(float a){float u=fract(a/6.2831853+.5)*180.,i=floor(u);vec2 p=texelFetch(CROWN,ivec2(int(i)%180,int(at.w)),0).xy,q=texelFetch(CROWN,ivec2((int(i)+1)%180,int(at.w)),0).xy;return mix(p,q,u-i);}\n" +
    "float rough(float a,float y){vec2 u=vec2(a*.31831+seed*.37,y*.00052+seed*.13);vec4 n=textureLod(N,u,0.),m=textureLod(N,u*vec2(3.,4.1)+.3,0.);vec4 e=textureLod(N,u*vec2(7.,3.2)+.7,0.);float up=sat((lev.x-40.-y)/(lev.x-40.-yTop-90.));return (1.+(n.r-.5)*.50+(m.g-.5)*.22+(abs(e.r-.5)-.1)*.22)*(up>0.?mix(1.,crown(a).x,up*up):1.);}\n" +
    "float lip(float a){return crown(a).y;}\n" +
    "vec2 turnd(vec2 v){float c=cos(at.z),s=sin(at.z);return vec2(v.x*c+v.y*s,-v.x*s+v.y*c);}\n";
  var V_COL = HEAD + SHARED + ROCK + "uniform vec2 rows;uniform float S,wrap,upk;out vec3 P;out vec3 lo;out vec3 nn;out float face;\n" +
    "vec3 skin(float a,float y,float R){float r=R*rough(a,y);return vec3(sin(a)*r,y,-cos(a)*r);}\n" +
    "void main(){int per=int(S)*2+2,c=gl_VertexID%per,r=gl_VertexID/per;float y=clamp(rows.x+float(r)*rows.y,yTop,yBot);vec4 b=bed(y);" +
    "float R=b.x,open=smoothstep(lev.x-60.,lev.x+260.,y),cd=min(mix(4000.,cutd,open),R*.985);" +
    "bool right=c>=int(S)+1;float i=right?float(c-int(S)-1):float(int(S)-c),sg=right?1.:-1.;face=0.;" +
    "float a0=open<=0.?0.:acos(cd/R),rg=rough(sg*a0,y),F=sqrt(max(R*R-cd*cd,0.))*(1.+(rg-1.)*.16),R0=open<=0.?R*rg:sqrt(F*F+cd*cd);cd=min(cd,R0*(open<=0.?1.:.985));float ac=open<=0.?0.:acos(cd/R0);vec2 l;nn=vec3(0.,0.,-1.);" +
    /* the two in the middle, on either side, are the face's corners */
    "if(i<1.){l=vec2(sg*R0*sin(ac),-cd);face=1.;}else{float t=(i-1.)/(S-1.),a=sg*(ac+(wrap-ac)*t*mix(1.,t,.35));float Ra=R*rough(a,y);l=i<2.?vec2(sg*R0*sin(ac),-cd):vec2(sin(a),-cos(a))*Ra;" +
    "float Ru=bed(max(y-14.,yTop)).x,Rd=bed(min(y+14.,yBot)).x;vec3 da=skin(a+.05,y,R)-skin(a-.05,y,R),dy=skin(a,y+14.,Rd)-skin(a,y-14.,Ru);nn=normalize(cross(dy,da));}" +
    "lo=vec3(l.x,y,l.y);if(open<=0.)lo.y-=lip(atan(l.x,-l.y))*upk*smoothstep(yTop+300.*upk,yTop,y);vec2 w=turnd(l),m=turnd(nn.xz);nn=vec3(m.x,nn.y,m.y);P=vec3(at.x+w.x,lo.y,at.y+w.y);gl_Position=put(P);}";
  /* what the face carries, layer by layer: 1 number, 2 test, 3 open, 4 source, 5 document */
  var F_COL = HEAD + SHARED + INK + ROCK + "uniform float front;in vec3 P;in vec3 lo;in vec3 nn;in float face;out vec4 o;\n" +
    "float hole(vec2 q){vec2 e=(q-gap.xy)/gap.zw;float w=texture(N,q*.0013+seed).g-.5,w2=texture(N,q*.006+seed).r-.5;float up=e.y<0.?2.1:5.;return pow(pow(abs(e.x),2.6)+pow(abs(e.y),up),.4)-1.+w*.34+w2*.10;}\n" +
    "void main(){vec2 p=vec2(gl_FragCoord.x,size.y-gl_FragCoord.y)/k+org;float dy=p.y+s0,z=P.z-cam.z,sc=cam.w/z;bool onface=face>.999;float ho=1.;" +
    "vec3 n=normalize(nn);" +
    "if(gap.z>0.&&onface){ho=hole(lo.xy);if(ho<0.)discard;}" +
    "DISC=0.;float t0;vec3 dk,lt;sky(p,dy,t0,dk,lt);vec3 sdk=dk,slt=lt;float d=day(dy),above=smoothstep(lev.x+40.,lev.x-120.,P.y);" +
    "vec4 b=bed(P.y),bu=bed(P.y-3.),bd=bed(P.y+3.);float ly=b.w,bk=floor(b.y),ed=b.y-bk,gy=max(fwidth(b.y),1e-5);" +
    "vec3 L=normalize(mix(vec3(.86,-.25,-.35),vec3(.93,-.30,-.42),above));float nl=sat(dot(n,L));" +
    "vec4 gs=textureLod(N,vec2(lo.x,P.y)*.0011+seed*.21,3.),g=texture(N,vec2(lo.x,P.y)*.0011+seed*.21),g2=texture(N,vec2(lo.x*.6,P.y*1.7)*.0052+seed*.4);" +
    "float hash=fract(sin(bk*12.9898+ly*78.233+seed)*43758.5453);float under2=smoothstep(.0,7.,bu.x-b.x),over2=smoothstep(.0,7.,b.x-bu.x);" +
    "if(!onface){n=normalize(n+vec3((g2.r-.5)*.8,(g2.g-.5)*1.1,(g2.b-.5)*.8));nl=sat(dot(n,L)*.72+.22);}float t,c;vec3 light=mix(MOON,vec3(.86,.89,1.),nl);float fl=b.z;" +
    "if(onface){" +
    "float base=.30+.16*(hash-.5)+.26*(g.r-.5)+.10*(g2.g-.5);float side=lo.x/max(b.x,1.);base+=.07*side;" +
    /* bed joints: every line between two beds, thinned only when the page cannot hold them */
    "float dens=gy*SP;t=base;" +
    "float q2=(P.y)/SP*k*sc;" +
    "if(ly>1.5&&ly<2.5){t=.18+.30*hash+.14*(g.r-.5);c=inkA(b.y,fl>.5?.70:t);if(dens<.55){float w=inkA(P.y*.9+lo.x*.02,fl>.5?.62:t*.9);c=mix(w,c,smoothstep(.22,.55,dens));}}" +
    "else if(ly>2.5&&ly<3.5){t=.24+.34*(g.r-.35)+.1*(g2.r-.5);c=inkA(lo.x*.62+P.y*.78+gs.g*34.,t);}" +
    "else if(ly>3.5&&ly<4.5){t=.36+.24*(hash-.5)+.12*(g.r-.5);float row=mod(bk,2.),jw=mix(34.,86.,fract(hash*7.3)),jx=abs(fract(lo.x/jw+row*.5+hash)-.5)*jw;c=inkA(P.y*1.0,t);float j=smoothstep(1.6/k,.5/k,(jx-.35)*sc);c*=1.-j*step(.001,1.-dens*.6)*smoothstep(.55,.2,dens);}" +
    "else if(ly>4.5){vec2 u=vec2(lo.x,P.y)/19.;vec2 id=floor(u);u-=id+.5;float r=fract(sin(dot(id,vec2(127.1,311.7)))*43758.5453)*6.2832;u+=.22*vec2(cos(r*3.),sin(r*5.));float wh=at.w;r=wh<.5||wh>2.5?r:(r-3.14)*.09;u=mat2(cos(r),-sin(r),sin(r),cos(r))*u;t=.30+.2*(g.r-.5);" +
    /* the floor is ruled with a sign, as a geologist's section rules its bedrock, and each of the four has its own */
    "vec2 va=vec2(abs(u.x),u.y-.2),vb=vec2(.19,-.4);float m=wh<.5?min(max(abs(u.x)-.24,abs(u.y)),max(abs(u.x),abs(u.y)-.24)):wh<1.5?length(va-vb*sat(dot(va,vb)/dot(vb,vb))):wh<2.5?max(abs(u.x)-.34,abs(u.y-.13*sin(u.x*12.))*.8):abs(length(u)-.15);m*=19.;float cr=smoothstep(1.1,.2,m*sc);c=mix(inkA(P.y*.8+lo.x*.08,t*.62),.95,cr*.8);}" +
    "else{t=base+.02+.10*fl;c=inkA(P.y+gs.g*16.,t);}" +
    /* the joint itself: dark below a bed that stands out, a line of light on its lip */
    "float jd=min(ed,1.-ed)/gy/k;if(dens<.42)c*=smoothstep(.35,1.25,jd*k*.8);" +
    "c*=1.-.55*under2*(1.-fl);light=mix(light,AMBER,fl*step(ly,3.5));" +
    /* the torn rim of the opening catches the light that comes through it */
    "if(gap.z>0.){float rim=smoothstep(.20,.0,ho);t=max(t,rim*.8);c=max(c,inkA(ho*42.,rim*.85));light=mix(light,AMBER,rim);}" +
    "}else{" +
    "float a=atan(lo.x,-lo.z);t=.03+.86*pow(nl,1.7)+.20*(g.r-.45);t*=1.-.55*under2;t+=.22*over2*nl;" +
    "c=inkA(P.y*.8+(gs.g-.5)*46.+(g2.r-.5)*6.,t);" +
    "vec3 cool=VIOLET,warm=AMBER;light=mix(light,mix(cool,warm,smoothstep(.18,.55,nl)),above);light=mix(light,AMBER,(1.-above)*(1.-d)*sun.w*.75*smoothstep(.25,.8,nl));" +
    "}" +
    /* the day turns the tones over: what was lit is paper now, what was dark is ink */
    "vec3 dark=mix(mix(NIGHT*.8,vec3(.07,.065,.17),above),INKD,smoothstep(0.,.5,d));" +
    "float cd2=mix(c,.52+.48*c,smoothstep(.2,1.,d)*.0);if(d>0.){float inv=1.-(1.-c)*(onface?.92:1.);c=mix(c,inv,d);}" +
    "light=mix(light,PAPER,smoothstep(.1,.8,d));" +
    /* distance and mist take the contrast out */
    "float hz=1.-exp(-max(z-cam.w*1.25,0.)/mix(1500.,17000.,above)),m=mist(P);float qt=front<1.?quiet2(vec2(p.x,dy)):1.;if(front>0.)qt=mix(qt,quiet(vec2(p.x,dy)),front);if(front<1.){vec2 sv=(p-sun.xy)/vec2(330.,420.);hz=max(hz,(1.-front)*sun.w*.96*exp(-dot(sv,sv)));}if(cam.y>lev.x)hz=max(hz,.94*smoothstep(lev.x+lev.y+360.,lev.x+lev.y-20.,P.y));" +
    "if(above>.01)c*=mix(1.,mix(.13,1.,quiet2(vec2(p.x,dy))),above)*(nlab>0?bare(p):1.);float keep=(1.-hz)*mix(1.,qt,1.-above);vec3 cc=lay(c,dark,light);vec3 bg=air(p,t0,sdk,slt);cc=mix(bg,cc,mix(keep,1.,above*.55));" +
    "vec4 w=cloudy(p,m*mix(1.,.74,held>.5?0.:veil*front));cc=mix(cc,w.rgb,w.a);o=vec4(cc,1.);}";

  /* the walls of the opening, from the face to the back */
  var V_HOLE = HEAD + SHARED + ROCK + "out vec3 P;out vec3 lo;const float TAU=6.2831853;void main(){int i=gl_VertexID/2;float a=float(i)/120.*TAU,b=float(gl_VertexID%2);vec2 d=vec2(cos(a),sin(a));float r=1.;" +
    /* the same outline the face is cut to, found along each direction */
    "for(int j=0;j<14;j++){vec2 q=gap.xy+d*r*gap.zw;float w=textureLod(N,q*.0013+seed,0.).g-.5,w2=textureLod(N,q*.006+seed,0.).r-.5;float up=d.y<0.?2.1:5.;vec2 e=abs(d*r);float h=pow(pow(e.x,2.6)+pow(e.y,up),.4)-1.+w*.34+w2*.10;r-=h*.7;}" +
    "vec2 q=gap.xy+d*r*gap.zw;lo=vec3(q,mix(-cutd,cutd*.15,b));vec2 w=turnd(vec2(q.x,lo.z));P=vec3(at.x+w.x,q.y,at.y+w.y);gl_Position=put(P);}";
  var F_HOLE = HEAD + SHARED + INK + ROCK + "in vec3 P;in vec3 lo;out vec4 o;void main(){vec2 p=vec2(gl_FragCoord.x,size.y-gl_FragCoord.y)/k+org;float dy=p.y+s0;vec3 n=normalize(cross(dFdx(P),dFdy(P)));if(n.z>0.)n=-n;" +
    "float d=day(dy),deep=sat((lo.z+cutd)/(cutd*1.15));vec4 g=texture(N,vec2(lo.z*.004,P.y*.004)+seed);float t=.10+.62*deep*sun.w+.25*(g.r-.5);" +
    "vec3 lt=mix(mix(VIOLET,AMBER,sat(.35+sun.w)),PAPER,smoothstep(.1,.8,d)),dk=mix(NIGHT*.8,INKD,smoothstep(0.,.5,d));float c=inkA(lo.z*.55+(g.g-.5)*22.,mix(t,.35+.5*t,d));o=vec4(lay(c,dk,lt),1.);}";

  /* the tops: every section of a piece is a hill, as high as its words */
  var V_TOP = HEAD + SHARED + ROCK + "in vec4 v;in vec4 who;out vec3 P;out vec3 lo;out float ht,kind,lit;uniform float small,chosen,tall;void main(){" +
    "kind=small;lit=0.;if(small<.5){float a=v.x,R=bed(yTop).x*rough(a>3.14159?a-6.2831853:a,yTop);vec2 l=vec2(sin(a),-cos(a))*R*v.y;lo=vec3(l.x,yTop-v.z*tall,l.y);vec2 w=turnd(l);P=vec3(at.x+w.x,yTop-v.z*tall,at.y+w.y);ht=v.z*tall;float e=lip(a>3.14159?a-6.2831853:a)*tall*smoothstep(.30,1.,v.y);P.y-=e;lo.y-=e;}" +
    "else{lo=vec3(v.x,v.y,v.z);P=vec3(who.x+v.x,lev.x+v.y,who.y+v.z);ht=max(0.,v.w);lit=mod(floor(who.z/exp2(chosen)),2.);}gl_Position=put(P);}";
  var F_TOP = HEAD + SHARED + INK + "in vec3 P;in vec3 lo;in float ht,kind,lit;out vec4 o;void main(){vec2 p=vec2(gl_FragCoord.x,size.y-gl_FragCoord.y)/k+org;float dy=p.y+s0,z=P.z-cam.z;" +
    "vec3 n=normalize(cross(dFdx(P),dFdy(P)));if(n.y>0.&&kind<.5)n=-n;if(dot(n,P-vec3(cam.x,cam.y,cam.z))>0.)n=-n;float t0;vec3 dk,lt;sky(p,dy,t0,dk,lt);vec3 sdk=dk,slt=lt;" +
    "vec3 L=normalize(vec3(.86,-.42,.12));float nl=sat(dot(n,L)),top=smoothstep(.15,.5,-n.y);vec4 g=texture(N,P.xz*.0023);" +
    "if(kind>.5&&quiet2(vec2(p.x,dy))<.55)discard;float t=.07+.86*pow(nl,1.1)+.10*(g.r-.45);float c;if(kind>.5)t=lit>.5?max(t*1.25,.30+.35*nl):t*.62;" +
    "if(kind<.5){float q=ht/7.;c=inkA(q+(g.g-.5)*.6,t);}else c=inkA(P.y*.10+lo.x*.012,t);" +
    "vec3 light=mix(VIOLET,AMBER,smoothstep(.1,.55,nl)),dark=vec3(.07,.065,.17);if(kind>.5){light=lit>.5?mix(AMBER,vec3(1.,.93,.78),.45*nl):mix(light,VIOLET,.45);}" +
    "c*=mix(.13,1.,quiet2(vec2(p.x,dy)));if(nlab>0)c*=bare(p);float hz=1.-exp(-max(z-1500.,0.)/21000.),m=mist(P);dark=mix(dark,sdk,hz);light=mix(light,slt,hz*.7);vec3 cc=lay(mix(c,sat(t0),hz*.6),dark,light);" +
    "vec4 w=cloudy(p,m);cc=mix(cc,w.rgb,w.a);o=vec4(cc,1.);}";

  /* the floor everything stands on: a survey sheet */
  var V_FLOOR = HEAD + SHARED + "in vec2 at;uniform float floorY;out vec3 P;void main(){float z=60.*pow(1400.,at.y),sx=at.x*(size.x/k+200.)-100.;P=vec3(cam.x+(sx-off.x)*z/cam.w,at.y>.9999?cam.y:floorY,cam.z+z);gl_Position=put(P);}";
  var F_FLOOR = HEAD + SHARED + INK + "in vec3 P;out vec4 o;void main(){vec2 p=vec2(gl_FragCoord.x,size.y-gl_FragCoord.y)/k+org;float dy=p.y+s0,z=P.z-cam.z,t0;vec3 dk,lt;sky(p,dy,t0,dk,lt);float d=day(dy);" +
    "vec4 n=textureGrad(N,P.xz/9000.,dFdx(P.xz)/9000.,dFdy(P.xz)/9000.);float f=(n.r*.75+n.g*.25)*34.;float g=max(length(vec2(dFdx(f),dFdy(f))),1e-5);float a=1.-smoothstep(.3,1.2,abs(fract(f)-.5)/g/k*1.);" +
    "float idx=step(abs(mod(floor(f),4.)-2.),.1);a*=(.35+.4*idx)*smoothstep(.4,.12,g)*exp(-z/30000.);vec3 bg=air(p,t0,dk,lt);" +
    "vec3 l=mix(VIOLET,INKD,smoothstep(.3,.8,d));vec4 w=cloudy(p,mist(P));o=vec4(mix(mix(bg,l,a*.55*quiet2(vec2(p.x,dy))),w.rgb,w.a),1.);}";

  /* every program is handed to the chip at once and asked for later, so that
     the page is never held up while they are made ready */
  var later = gl.getExtension("KHR_parallel_shader_compile");
  function prog(v, f, names) {
    var P = gl.createProgram();
    [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]].forEach(function (q) { var s = gl.createShader(q[0]); gl.shaderSource(s, q[1]); gl.compileShader(s); gl.attachShader(P, s); });
    (names || []).forEach(function (n, j) { gl.bindAttribLocation(P, j, n); });
    gl.linkProgram(P); return { p: P, u: {} };
  }
  function done(P) { return !later || gl.getProgramParameter(P.p, later.COMPLETION_STATUS_KHR); }
  function ready(P) {
    if (!gl.getProgramParameter(P.p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(P.p) + gl.getAttachedShaders(P.p).map(function (s) { return gl.getShaderInfoLog(s); }).join("\n"));
    for (var i = gl.getProgramParameter(P.p, gl.ACTIVE_UNIFORMS); i--;) { var a = gl.getActiveUniform(P.p, i).name; P.u[a.replace("[0]", "")] = gl.getUniformLocation(P.p, a); }
  }
  var pSky, pSea, pCol, pHole, pTop, pFloor, tN, tC, tBed, vNone, vGrid, vTops = [], vSmall, colIx, colN, holeN, gridN;
  function tex(unit, w, h, fmt, wrap, mip) {
    var t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texStorage2D(gl.TEXTURE_2D, mip ? 1 + Math.floor(Math.log2(Math.max(w, h))) : 1, fmt, w, h);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, mip ? gl.LINEAR : gl.NEAREST);
    return t;
  }
  function bake(P, t, w, h, src) {
    var f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
    gl.viewport(0, 0, w, h); gl.useProgram(P.p); gl.uniform2f(P.u.size, w, h); if (src != null) gl.uniform1i(P.u.A, src);
    gl.bindVertexArray(vNone); gl.disable(gl.DEPTH_TEST); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(f);
  }
  function buffer(kind, data) { var b = gl.createBuffer(); gl.bindBuffer(kind, b); gl.bufferData(kind, data, gl.STATIC_DRAW); return b; }
  function grid(nx, ny) {
    var v = new Float32Array((nx + 1) * (ny + 1) * 2), ix = new Uint32Array(nx * ny * 6), i, j, o = 0, a;
    for (j = 0; j <= ny; j++) for (i = 0; i <= nx; i++) { v[o++] = i / nx; v[o++] = j / ny; }
    for (o = 0, j = ny - 1; j >= 0; j--) for (i = 0; i < nx; i++) { a = j * (nx + 1) + i; ix[o++] = a; ix[o++] = a + 1; ix[o++] = a + nx + 1; ix[o++] = a + 1; ix[o++] = a + nx + 2; ix[o++] = a + nx + 1; }
    return [v, ix];
  }

  /* ------------------------------------------------------------ the land */
  var GOLD = Math.PI * (3 - Math.sqrt(5)), S = 34, ROWS = 760;
  function rand(n) { var x = Math.sin(n * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); }
  /* the hills of a piece: its sections on a spiral, the first in the middle and
     the last at the rim, as they stand on the Atlas; each as high as its words */
  function hills(secs, tall, seed) {
    var n = secs.length || 1, most = Math.max.apply(null, secs.concat(1));
    return secs.map(function (w, i) {
      var r = Math.sqrt((i + .35) / n) * .80, a = i * GOLD;
      return [Math.sin(a) * r, -Math.cos(a) * r, Math.pow(w / most, .62) * tall, .62 / Math.sqrt(n) + .06, rand(seed + i * 3.3) * 6.3, rand(seed + i * 8.1) * 6.3, 3 + Math.floor(rand(seed + i * 5.7) * 3)];
    });
  }
  /* each hill has spurs and gullies running down from its top */
  function ground(H, x, y, rr) {
    var h = 0, i, q, d, e, a;
    for (i = 0; i < H.length; i++) {
      q = H[i]; d = Math.hypot(x - q[0], y - q[1]) / q[3]; if (d > 3.4) continue; a = Math.atan2(y - q[1], x - q[0]);
      d *= 1 + Math.min(1, d) * (.20 * Math.sin(q[6] * a + q[4] + d * .9) + .13 * Math.sin((q[6] * 2 + 3) * a + q[5] - d * 1.3)); if (d > 2.6) continue;
      e = q[2] * Math.pow(1 - d / 2.6, 1.75); h = Math.max(h, e) + Math.min(h, e) * .30;
    }
    return h * Math.min(1, (1 - rr) * 4.5) + 14 * (1 - rr * rr);
  }
  /* an island that is read, close to: every section is a crag, as high and as broad as
     its words, cut into benches; none is rounded off to look like the next */
  function crags(secs, tall, seed) {
    var n = secs.length || 1, most = Math.max.apply(null, secs.concat(1));
    return secs.map(function (w, i) {
      var k = w / most, r = n < 2 ? 0 : Math.sqrt((i + .35) / n) * .82, a = i * GOLD;
      return [Math.sin(a) * r, -Math.cos(a) * r, (.10 + .90 * Math.pow(k, .92)) * tall, (.115 + .20 * Math.sqrt(k)) * Math.pow(12 / Math.max(n, 5), .30), rand(seed + i * 3.3) * 6.3, rand(seed + i * 8.1) * 6.3, 2 + Math.floor(rand(seed + i * 5.7) * 3)];
    });
  }
  function bluff(H, x, y, rr, seed) {
    var h = 0, i, q, d, a, e, u;
    for (i = 0; i < H.length; i++) {
      q = H[i]; d = Math.hypot(x - q[0], y - q[1]) / q[3]; if (d > 3.6) continue; a = Math.atan2(y - q[1], x - q[0]);
      d *= 1 + Math.min(1, d) * (.24 * Math.sin(q[6] * a + q[4] + d) + .10 * Math.sin((q[6] * 2 + 3) * a + q[5])); if (d > 2.6) continue;
      u = 1 - d / 2.6; e = q[2] * (.62 * Math.pow(u, 1.25) + .38 * Math.pow(u, 3.2)); h = Math.max(h, e) + Math.min(h, e) * .22;
    }
    /* benches: flat, then a step, at uneven heights */
    var step = 33, t = h / step + .35 * Math.sin(x * 7 + seed) * Math.sin(y * 6 - seed), f = Math.floor(t), g = t - f; g = g < .58 ? g * .22 : .1276 + (g - .58) * 2.077;
    h = Math.max(0, (f + g) * step) * .72 + h * .28;
    return h * Math.min(1, (1 - rr) * 8) + 8 * (1 - rr);
  }
  /* the outline: it stands out where the piece's long sections are and falls back
     where they are short; the two longest near the rim run out as spurs. The rim
     itself is broken: it stands higher where the outline does, in steps */
  var tops = [], RIM = null;
  function outline() {
    if (RIM) return RIM;
    var N = 180, d = new Float32Array(N * MANY * 4), i, j, k;
    for (i = 0; i < MANY; i++) {
      var secs = D.pieces[i][1], n = secs.length, most = Math.max.apply(null, secs.concat(1)), f = [], top = 0;
      var far = secs.map(function (w, j) { return [w, j]; }).filter(function (q) { return n > 3 && q[1] > n * .3; }).sort(function (p, q) { return q[0] - p[0]; }).slice(0, 2);
      function off(k, j) { var x = (k / N * 2 - 1) * Math.PI - j * GOLD; return x - Math.round(x / 2 / Math.PI) * 2 * Math.PI; }
      for (k = 0; k < N; k++) { var v = 0; for (j = 0; j < n; j++) v += secs[j] / most * ((j + .35) / n) * Math.exp(-Math.pow(off(k, j) / .34, 2)); f.push(v); top = Math.max(top, v); }
      var at0 = 0, block = [], last = 0;
      while (at0 < N) { var len = 4 + Math.floor(rand(i * 31 + at0 * 1.7) * 15), b = rand(i * 13 + at0 * 2.9) - .5; for (k = 0; k < len && at0 + k < N; k++) block.push(k ? b : (b + last) / 2); last = b; at0 += len; }
      for (k = 0; k < N; k++) {
        var g = f[k] / (top || 1), spur = 0; far.forEach(function (q, m) { spur += (m ? .20 : .34) * Math.exp(-Math.pow(off(k, q[1]) / (m ? .13 : .17), 2)); });
        d[(i * N + k) * 4] = .74 + .30 * g + .10 * block[k] + spur; d[(i * N + k) * 4 + 1] = (g - .45) * 95 + block[k] * 62 - spur * 90;
      }
    }
    return RIM = d;
  }
  function rims() { tex(4, 180, MANY, gl.RGBA32F, gl.CLAMP_TO_EDGE, false); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 180, MANY, gl.RGBA, gl.FLOAT, outline()); }
  /* a third of an island's rings at a time, so that nothing else has to wait long for it */
  function capOf(i, part, v) {
    var secs = D.pieces[i][1], H = crags(secs, 330, i * 31.7), rs = 84, as = 288, ix = [], r, a, x, y, o;
    for (r = part * 28 + (part ? 1 : 0); r <= part * 28 + 28; r++) for (a = 0; a <= as; a++) { var rr = Math.pow(r / rs, .85), an = a / as * 2 * Math.PI; x = Math.sin(an) * rr; y = -Math.cos(an) * rr; var z = bluff(H, x, y, rr, i * 2.3), q = Math.max(0, (rr - .3) / .7), k = Math.floor((an / 2 / Math.PI + .5) * 180) % 180; tops[i] = Math.max(tops[i] || 0, z + outline()[(i * 180 + k) * 4 + 1] * q * q * (3 - 2 * q)); v.push(an, rr, z, 0); }
    if (part < 2) return;
    for (r = 0; r < rs; r++) for (a = 0; a < as; a++) { o = r * (as + 1) + a; ix.push(o, o + 1, o + as + 1, o + 1, o + as + 2, o + as + 1); }
    return [new Float32Array(v), new Uint32Array(ix)]; }
  /* the other pieces, out to the horizon: as wide as their words, as high as
     their longest section, seventeen rings of twenty-four */
  function others(first, last, parts) {
    var v = parts[0], who = parts[1], ix = parts[2], n = D.pieces.length, i, r, a, SEG = 30, prof;
    for (i = first; i < last; i++) {
      var w = D.pieces[i][0], secs = D.pieces[i][1], j = i - MANY, R = 80 + 1.35 * Math.sqrt(w), tall = 45 + 3.4 * Math.sqrt(Math.max.apply(null, secs.concat(1)));
      var far = 7600 + 27000 * Math.pow((j + .5) / (n - MANY), 1.2), ang = far < 17000 ? .02 + rand(i * 3.1) * .44 : (rand(i * 3.1) - .5) * 1.28, cx = Math.tan(ang) * far, cz = far, base = v.length / 4, lift = 190 + 200 * rand(i * 7.7);
      var H = hills(secs.length > 26 ? secs.slice().sort(function (p, q) { return q - p; }).slice(0, 26) : secs, tall, i * 7.1);
      prof = [[0, 1], [.28, 1], [.52, 1], [.76, 1], [.93, 1], [1, 1], [1.0, .93], [.9, .74], [.76, .5], [.6, .22], [.45, -.1], [.33, -.5], [.24, -1.1], [.2, -1.9]];
      for (r = 0; r < prof.length; r++) for (a = 0; a <= SEG; a++) {
        var an = a / SEG * 2 * Math.PI, ed = 1 + (rand(i * 17 + (a % SEG) * 5.3) - .5) * .22 + (rand(i * 7 + Math.floor((a % SEG) / 5) * 9.1) - .5) * .3, jag = r > 5 ? 1 + (rand(i * 5.1 + (a % SEG) * 3.3 + r * 8.8) - .5) * .28 : 1;
        var rr = prof[r][0] * R * ed * jag, x = Math.sin(an) * prof[r][0], y = -Math.cos(an) * prof[r][0], up = r < 6 ? ground(H, x, y, Math.min(1, prof[r][0])) : 0;
        v.push(Math.sin(an) * rr, -(lift + (r < 6 ? 0 : -(1 - prof[r][1]) * (lift + 60)) + up), -Math.cos(an) * rr, up); who.push(cx, cz, D.pieces[i][2], 0);
      }
      for (r = 0; r < prof.length - 1; r++) for (a = 0; a < SEG; a++) { var o = base + r * (SEG + 1) + a; ix.push(o, o + 1, o + SEG + 1, o + 1, o + SEG + 2, o + SEG + 1); }
    }
  }

  function build(then) {
    var a, b, c, all, t, i, steps = [];
    vNone = gl.createVertexArray();
    function attr(i, n, data) { buffer(gl.ARRAY_BUFFER, data); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 0, 0); }
    steps.push(function () {
      a = prog(VQ, F_NOISE); b = prog(VQ, F_CLOUD); c = prog(VQ, F_SLOPE); pSky = prog(VQ, F_SKY); pSea = prog(V_SEA, F_SEA, ["at"]); pCol = prog(V_COL, F_COL);
      pHole = prog(V_HOLE, F_HOLE); pTop = prog(V_TOP, F_TOP, ["v", "who"]); pFloor = prog(V_FLOOR, F_FLOOR, ["at"]); all = [a, b, c, pSky, pSea, pCol, pHole, pTop, pFloor];
    });
    steps.push(function () { var m = here && !phone ? grid(300, 260) : grid(150, 150); vGrid = gl.createVertexArray(); gl.bindVertexArray(vGrid); attr(0, 2, m[0]); buffer(gl.ELEMENT_ARRAY_BUFFER, m[1]); gridN = m[1].length; });
    D.isles.forEach(function (_q, i) { var v = []; steps.push(function () { capOf(i, 0, v); }, function () { capOf(i, 1, v); }, function () { var q = capOf(i, 2, v), g = gl.createVertexArray(); gl.bindVertexArray(g); attr(0, 4, q[0]); buffer(gl.ELEMENT_ARRAY_BUFFER, q[1]); vTops.push([g, q[1].length]); }); });
    var parts = [[], [], []], from = 0;
    for (i = MANY; i < D.pieces.length; i += 5) (function (i) { steps.push(function () { others(i, Math.min(D.pieces.length, i + 5), parts); }); }(i));
    steps.push(function () {
      vSmall = [gl.createVertexArray(), parts[2].length]; gl.bindVertexArray(vSmall[0]); attr(0, 4, new Float32Array(parts[0])); attr(1, 4, new Float32Array(parts[1])); buffer(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(parts[2]));
      var per = S * 2 + 2, ix = new Uint32Array(ROWS * (per - 1) * 6), o = 0, r, j, i;
      for (r = 0; r < ROWS; r++) for (j = 0; j < per - 1; j++) { i = r * per + j; ix[o++] = i; ix[o++] = i + 1; ix[o++] = i + per; ix[o++] = i + 1; ix[o++] = i + per + 1; ix[o++] = i + per; }
      colIx = gl.createVertexArray(); gl.bindVertexArray(colIx); buffer(gl.ELEMENT_ARRAY_BUFFER, ix); colN = (per - 1) * 6; gl.bindVertexArray(null);
    });
    steps.push(function () { if (!all.every(done)) return true; });
    [0, 1, 2, 3, 4, 5, 6, 7, 8].forEach(function (i) { steps.push(function () { ready(all[i]); }); });
    steps.push(function () { tN = tex(0, 512, 512, gl.RGBA16F, gl.REPEAT, true); bake(a, tN, 512, 512); gl.bindTexture(gl.TEXTURE_2D, tN); gl.generateMipmap(gl.TEXTURE_2D); });
    steps.push(function () {
      rims(); t = tex(3, 1024, 1024, gl.RGBA16F, gl.REPEAT, false); bake(b, t, 1024, 1024);
      tC = tex(1, 1024, 1024, gl.RGBA16F, gl.REPEAT, true); bake(c, tC, 1024, 1024, 3); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tC); gl.generateMipmap(gl.TEXTURE_2D);
      var an = gl.getExtension("EXT_texture_filter_anisotropic"); if (an) gl.texParameterf(gl.TEXTURE_2D, an.TEXTURE_MAX_ANISOTROPY_EXT, 4);
      gl.deleteTexture(t);
    });
    (function next() { var again; try { again = steps[0](); } catch (e) { if (here) root.classList.remove("on"); console.error(e.message); return; } if (!again) steps.shift(); if (steps.length) setTimeout(next, again ? 12 : 0); else then(); }());
  }

  /* ------------------------------------------------------- the page's own measures */
  var Q = 1, W, H, K, M, HZ, FOCAL, CX, RMAX, RING, UP = 1, TALL = 1, G = {}, words = [], give = 1;
  var at = 0, turn = 0, turnTo = 0, phone = false;
  /* all that follows from the window alone: where the eye is, how large things are, how far off */
  function size(w, h) {
    W = w; phone = W < 900; H = h; HZ = Math.round(H * (phone ? .34 : .31)); M = Math.round(H * .05);
    FOCAL = phone ? 820 : Math.max(1150, W * .86); CX = phone ? W * .5 : W * .70; RMAX = phone ? W * .455 : Math.min(W * .22, 600); UP = phone ? 1 : RMAX / 317; TALL = phone ? .60 : UP * .92; RING = phone ? 1150 : Math.max(1230, W * .87);
  }
  /* and what follows from where the page has its words. said is how far down the words of the opening come */
  function levels(y, cloud, said) {
    G.y = y; G.cloud = cloud; G.half = phone ? 130 : 165; G.rim = G.cloud - (phone ? 390 : 640 * UP); G.gapH = phone ? 92 : 118 * UP;
    G.gapY = G.y[3] + said + (phone ? 100 + G.gapH : 34); G.meet = G.gapY - H * (phone ? .70 : .60);
    G.dayA = G.gapY - 6; G.dayB = Math.min(G.y[4] + 40, G.gapY + H * .42); G.floor = G.y[6] + H * .10;
  }
  /* the page is laid out in heights of the window (isles.css), so the gate, which has no page, knows
     where the cloud lies from the window alone. The audit lays the two pictures over each other, and so says if this is ever no longer true */
  var LAID = [[1, 2.92, 3.88, 4.84, 6.12, 7.12, 7.9, 2.348], [1, 2.8, 3.98, 5.16, 6.88, 8.06, 9.02, 2.338]];
  function laid(w, h) { size(w, h); var l = LAID[phone ? 1 : 0].map(function (v) { return v * H; }); levels(l.slice(0, 7), l[7], H * .3); beds(); }
  /* a level of the page to the rock's half width there: for each piece, one
     number for each pixel of the page. Between 0 and 1 a bed is its record's
     own value; how wide a whole layer can be is how many records it holds. */
  function beds() {
    var y0 = Math.floor(G.rim) - 4, n = Math.min(8190, Math.ceil(G.floor + 40 - y0)), d = new Float32Array(n * MANY * 4), i, j, y;
    G.yoff = y0; G.n = n; G.gaps = []; var CUT = RMAX * .40;
    for (i = 0; i < MANY; i++) {
      var L = D.isles[i].beds, words = D.pieces[i][0], cap = RMAX * (.80 + .28 * Math.min(1, Math.sqrt(words / 9000)));
      var full = L.map(function (b) { return b && b.w ? RMAX * (.80 + .20 * Math.min(1, Math.log10(b.w.length + 1) / 2.6)) : RMAX * .96; });
      var set = [];                                              // from, to, layer, beds, full
      for (j = 0; j < 5; j++) { var a = G.y[j + 1], b = G.y[j + 2], pad = (b - a) * .085; set.push([a + (j ? pad : pad * .6), b - pad * .2, j + 1, L[j], full[j]]); }
      for (y = 0; y < n; y++) {
        var dy = y0 + y, R, bk = 0, fl = 0, ly = 0, o = (i * n + y) * 4;
        if (dy < G.cloud) { var t = Math.max(0, (dy - G.rim) / (G.cloud - G.rim)), st = t * 8 + .5 * Math.sin(t * 9 + i * 2), fl2 = Math.floor(st), fr = st - fl2, tt = (fl2 + fr * .25 + .75 * Math.pow(fr, 3)) / 8.4; tt = Math.max(0, Math.min(1, tt)); R = cap * (1 - .80 * Math.pow(tt, .86) + .03 * Math.sin(t * 31 + i)); bk = st; }
        else {
          var neck = cap * .215, first = set[0], u = Math.min(1, (dy - G.cloud) / (first[0] - G.cloud)); R = neck + (full[0] * .82 - neck) * (1 - Math.pow(1 - u, 1.7)); bk = u * 14;
          for (j = 0; j < 5; j++) {
            var s = set[j]; if (dy < s[0]) continue;
            if (dy < s[1]) {
              ly = s[2]; var b2 = s[3], v = (dy - s[0]) / (s[1] - s[0]);
              if (b2 && b2.w) { bk = v * b2.w.length; var q = Math.min(b2.w.length - 1, Math.floor(bk)); /* the cut face is what is read, so it is the face that is as wide as the record, and the column is what carries it */
                R = Math.sqrt(Math.pow(Math.sqrt(s[4] * s[4] - CUT * CUT) * (b2.p ? b2.w[q] : .50 + .50 * b2.w[q]), 2) + CUT * CUT); fl = b2.f.indexOf(q) >= 0 ? 1 : 0; }
              else if (ly === 3) { bk = v * 7; R = s[4] * .97; }
              else { bk = v * 16; R = s[4] * (1.0 + .35 * v * v); }
            } else { ly = s[2] + .25; var nx = set[j + 1]; bk = (dy - s[1]) / 16; R = nx ? Math.max(s[4], nx[4]) * .93 : s[4] * 1.35; fl = 0; }
          }
          if (dy > G.floor - 60) R *= 1 + .5 * Math.pow((dy - G.floor + 60) / 60, 2);
        }
        d[o] = R; d[o + 1] = bk; d[o + 2] = fl; d[o + 3] = ly;
      }
      var g = L[2], face = Math.sqrt(Math.pow(full[2] * .97, 2) - CUT * CUT); G.gaps.push([(i % 2 ? .1 : -.06) * face * (1 - g), G.gapY, Math.max(16, g * face), G.gapH]);
    }
    if (!made) return; if (tBed) gl.deleteTexture(tBed); tBed = tex(2, n, MANY, gl.RGBA32F, gl.CLAMP_TO_EDGE, false);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, n, MANY, gl.RGBA, gl.FLOAT, d);
  }
  /* ------------------------------------------------------------- a picture */
  var clock = 0, made = false, count = 0;
  function ease(x) { x = Math.max(0, Math.min(1, x)); return x * x * x * (x * (x * 6 - 15) + 10); }
  function view(s) {
    var c = {}, go = 1 - ease(s / (H * 1.02)), back = phone ? 1.7 : 1.45, eye = s + HZ;
    c.y = eye + go * H * (phone ? .92 : .56); c.hz = HZ + go * H * (phone ? .25 : .13); c.z = -go * FOCAL * back; c.off = CX + (phone ? 0 : -W * .018) * go; c.x = 0; c.go = go;
    if (go <= 0) {
      var low = phone ? .70 : .60, a = ease((s - (G.cloud + H * .2)) / (G.meet - H * .25 - G.cloud - H * .2)), b = ease((s - G.meet - H * .45) / (H * 1.6));
      c.hz = HZ + (H * low - HZ) * (a - b); c.y = s + c.hz;
      /* it lands: the eye stays above the floor, and the horizon goes up with the page */
      var foot = G.floor - H * .22, over = c.y - foot + 160; if (over > 0) { c.y = foot - 160 + 160 * (1 - Math.exp(-over / 160)); c.hz = c.y - s; }
    }
    c.veil = ease((c.y - (G.cloud - G.half - 560)) / 420) * (1 - ease((c.y - G.cloud - G.half * .5) / 330));
    return c;
  }
  /* THE WALK. At the foot of the rock the reader goes on scrolling, but the camera goes no deeper: the
     scroll brings the ring round instead, one rock for every stop, and after the last the two go on together.
     For a scroll p of the page: s is how deep the camera is, n how many rocks have come round.
     It stops at hold and stands for len; within soft of either end its speed goes evenly from all to none, or
     back, so nothing jumps. stops are the scrolls at which the words of each next rock are read, and
     there the ring rests. All of it follows from p alone, so scrolling back runs it back. */
  function walk(p, hold, len, soft, rest, stops) {
    var a = p - hold + soft, b = a - len, k = 4 * soft, n = 0, from = hold;
    stops.forEach(function (to) { n += ease((p - from - rest) / (to - from - 2 * rest)); from = to; });
    return { s: a <= 0 ? p : a < 2 * soft ? p - a * a / k : b <= 0 ? hold : b < 2 * soft ? hold + b * b / k : p - len, n: n };
  }
  /* walked is how far the walk has brought the ring, apart how far the page has gone on without the camera */
  var walked = 0, apart = 0;
  function deep(p) {
    var w = walk(p, G.hold, G.len, still.matches ? 1 : H * .08, H * .07, G.stops);
    walked = still.matches ? Math.round(w.n) : w.n; apart = p - w.s; return w.s;
  }
  function front() { return (at + Math.round(walked)) % MANY; }
  /* how far a rock is the one in front: 1 or 0, and between them only while the walk brings the next one round */
  function ahead(i) { var d = i - at - walked; d -= Math.round(d / MANY) * MANY; return ease(1 - Math.abs(d)); }
  function common(P, c, s0, t) {
    var u = P.u; now = P; gl.useProgram(P.p);
    gl.uniform2f(u.size, cv.width, cv.height); gl.uniform2f(u.off, c.off, c.hz + M); gl.uniform1f(u.k, K); gl.uniform1f(u.s0, s0); gl.uniform1f(u.time, t); gl.uniform1f(u.SP, c.sp ? c.sp * K : Math.max(5, (phone ? 3.6 : 4.3) * K)); gl.uniform1f(u.zoom, FOCAL / (c.f || FOCAL)); gl.uniform2f(u.org, c.org ? c.org[0] : 0, c.org ? c.org[1] : 0); gl.uniform1f(u.give, ease(give));
    gl.uniform2f(u.win, c.win ? c.win[0] : cv.width / K, c.win ? c.win[1] : cv.height / K); if (u.wide) gl.uniform2f(u.wide, c.wide ? c.wide[0] : -120, c.wide ? c.wide[1] : cv.width / K + 120);
    gl.uniform4f(u.cam, c.x, c.y, c.z, c.f || FOCAL); gl.uniform4f(u.lev, G.cloud, G.half, G.dayA, G.dayB); gl.uniform1i(u.N, 0); gl.uniform1i(u.C, 1); gl.uniform1i(u.BED, 2); gl.uniform1i(u.CROWN, 4); gl.uniform1i(u.LB, 5);
    gl.uniform4fv(u.sun, c.sun); gl.uniform1f(u.veil, c.veil); gl.uniform1f(u.under, c.under); gl.uniform1i(u.nb, c.nb); gl.uniform1i(u.nlab, c.nl); if (u.lab && c.nl) { gl.uniform4fv(u.lab, c.lab); gl.uniform2f(u.labY, c.labY[0], c.labY[1]); } gl.uniform1f(u.held, c.held); if (u.box) gl.uniform4fv(u.box, c.box);
  }
  /* the rock that is read stands in the front plane; the ring's middle lies behind it and,
     once the camera is down, to the right, so that no other rock stands where the words are */
  var aside = 0, near = 1, LEAN = MANY % 2 ? 0 : .22;
  /* seen from above the ring is level; but when their number is even one island stands straight
     behind the one in front, so the ring leans a little and its name stands clear */
  function lean(go) { return (W < 1250 ? .74 : .63) * (1 - go) + LEAN * go; }
  function place(i) { var a = (i - turn - walked) * 2 * Math.PI / MANY, b = a - aside, z0 = FOCAL + RMAX * .40; return [RING * near * (Math.sin(aside) + Math.sin(b)), z0 + RING * near * (Math.cos(aside) - Math.cos(b)), -a - (still.matches ? .04 : .30), i, a]; }
  /* the opening of a rock that stands sideways is shut, and opens as it comes round */
  function hole(p) { var g = G.gaps[p[3]], f = Math.max(0, Math.min(1, (Math.cos(p[4]) - .4) / .45)); return [g[0], g[1], f ? g[2] * (.3 + .7 * f) : 0, g[3] * (.3 + .7 * f)]; }
  function draw(s, t) {
    s = deep(s);
    if (!still.matches) return scene(s, t, view(s), 0);
    var c, seam = Math.round((H + 2 * M - (G.cloud - s + M)) * K);           // from the foot of the plate, as the chip counts
    gl.enable(gl.SCISSOR_TEST);
    if (seam < cv.height) { gl.scissor(0, Math.max(0, seam), cv.width, cv.height); c = view(0); c.hz -= s; c.veil = 0; scene(s, t, c, 1); }
    if (seam > 0) { gl.scissor(0, 0, cv.width, Math.min(cv.height, seam)); c = view(H * 3); c.y = G.gapY; c.hz = G.gapY - s; c.veil = 0; scene(s, t, c, 1); }
    gl.disable(gl.SCISSOR_TEST);
  }
  /* the first picture is made one kind of thing at a time, as the chip has to
     get ready for each and the page should not wait for all of them at once */
  var only = null, now = null;
  function paint(n) { if (!only || only === now) gl.drawElements(gl.TRIANGLES, n, gl.UNSIGNED_INT, 0); }
  function scene(s, t, c, held) {
    count++;
    stand(c);
    var F = c.f || FOCAL, s0 = s - M, fr = front(), i, j, o, Hc = cv.height / K, ox = c.org ? c.org[1] : 0, g = G.gaps[at], u;
    /* the sun stands on the horizon in the opening, and is up by the time the opening has gone by */
    var pl = place(at + walked), cr = Math.cos(pl[2]), rise = held ? 1 : 1 - Math.min(1, Math.max(0, (G.meet - s) / (H * .8)));
    var gx = c.off + g[0] * cr - RMAX * .17 * Math.sin(pl[2]);
    if (c.y < G.cloud) c.sun = [c.off + W * (phone ? .2 : .10) * F / FOCAL, c.hz + M, 0, 0]; else c.sun = [gx, c.hz + M + (phone ? 40 : 66) * (1 - rise) - 8, (phone ? 40 : 62), Math.pow(rise, 1.6)];
    var bx = words.map(function (b) { return [b[0], b[1] - apart, b[2], b[3] - apart]; }).filter(function (b) { return b[3] > s0 - 60 && b[1] < s0 + Hc + 60; }).slice(0, 8); c.held = held; c.nb = bx.length; c.under = Math.max(0, Math.min(1, (c.y - G.cloud + 110) / 170)); c.under *= c.under * (3 - 2 * c.under); c.box = new Float32Array(32); bx.forEach(function (b, q) { c.box.set(b, q * 4); });
    c.nl = 0; if (here && c.y < G.cloud) label(c, s);
    gl.viewport(0, 0, cv.width, cv.height); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.disable(gl.CULL_FACE); gl.clear(gl.DEPTH_BUFFER_BIT);
    /* near things first, so what they hide is never worked out */
    var order = D.isles.map(function (_a, n) { return place(n); }).sort(function (p, q) { return p[1] - q[1]; });
    common(pCol, c, s0, t); u = pCol.u; gl.bindVertexArray(colIx);
    gl.uniform1f(u.cutd, RMAX * .40); gl.uniform1f(u.yTop, G.rim); gl.uniform1f(u.yBot, G.floor); gl.uniform1f(u.yoff, G.yoff); gl.uniform1f(u.S, S); gl.uniform1f(u.upk, TALL);
    order.forEach(function (p) {
      var z = p[1] - RMAX - c.z, sc = F / z, a, b, step, n; if (z < 200) return;
      a = Math.max(G.rim, c.y - (c.hz + M - ox) / sc - 20); b = Math.min(c.y < G.cloud ? G.cloud + G.half : G.floor, c.y + (Hc + ox - c.hz - M) / sc + 20); if (b <= a) return;
      if (c.y > G.cloud + G.half) a = Math.max(a, G.cloud - 60);
      step = Math.pow(2, Math.max(1, Math.ceil(Math.log2((b - a) / (ROWS - 4))))); step = Math.max(step, Math.pow(2, Math.ceil(Math.log2((p[3] === fr ? 2 : 3.2) / sc) - .001))); n = Math.min(ROWS, Math.ceil((b - a) / step) + 2);
      gl.uniform4f(u.at, p[0], p[1], p[2], p[3]); gl.uniform1f(u.seed, p[3] * 1.7 + .6); gl.uniform2f(u.rows, Math.floor(a / step) * step, step); gl.uniform4fv(u.gap, hole(p)); gl.uniform1f(u.front, ahead(p[3])); gl.uniform1f(u.wrap, Math.abs(p[4] - Math.round(p[4] / 6.2832) * 6.2832) < .2 && c.y > G.cloud ? 1.95 : 3.05);
      paint(n * colN);
    });
    if (G.gapY > s0 - 200 && G.gapY < s0 + Hc + 200) {
      common(pHole, c, s0, t); u = pHole.u; gl.bindVertexArray(vNone); gl.uniform1f(u.cutd, RMAX * .40); gl.uniform1f(u.yoff, G.yoff);
      order.forEach(function (p) { var q = hole(p); if (!q[2]) return; gl.uniform4f(u.at, p[0], p[1], p[2], p[3]); gl.uniform1f(u.seed, p[3] * 1.7 + .6); gl.uniform4fv(u.gap, q); if (!only || only === now) gl.drawArrays(gl.TRIANGLE_STRIP, 0, 242); });
    }
    if (c.y < G.cloud - 20) {
      common(pTop, c, s0, t); u = pTop.u; gl.uniform1f(u.yTop, G.rim); gl.uniform1f(u.yoff, G.yoff); gl.uniform1f(u.small, 0); gl.uniform1f(u.tall, TALL); gl.uniform1f(u.chosen, at);
      order.forEach(function (p) { gl.uniform4f(u.at, p[0], p[1], p[2], p[3]); gl.uniform1f(u.seed, p[3] * 1.7 + .6); gl.bindVertexArray(vTops[p[3]][0]); paint(vTops[p[3]][1]); });
      gl.uniform1f(u.small, 1); gl.bindVertexArray(vSmall[0]); paint(vSmall[1]);
    }
    if (c.y < G.cloud) { common(pSea, c, s0, t); gl.uniform1f(pSea.u.roof, 0); gl.uniform1f(pSea.u.reach0, 260); gl.uniform1f(pSea.u.reach1, 80000); gl.bindVertexArray(vGrid); paint(gridN); }
    else {
      if (c.y > G.cloud + G.half * .2 && c.y < G.cloud + 1900) { common(pSea, c, s0, t); gl.uniform1f(pSea.u.roof, 1); gl.uniform1f(pSea.u.reach0, 200); gl.uniform1f(pSea.u.reach1, 60000); gl.bindVertexArray(vGrid); paint(gridN); }
      if (c.y < G.floor - 4) { common(pFloor, c, s0, t); gl.uniform1f(pFloor.u.floorY, G.floor); gl.bindVertexArray(vGrid); paint(gridN); }
    }
    common(pSky, c, s0, t); gl.bindVertexArray(vNone); if (!only || only === now) gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (!here) return;
    holder.style.transform = "translate3d(0," + (s0 + apart) + "px,0)";
    tabbar.classList.toggle("day", s + H - 40 > (G.dayA + G.dayB) / 2); tabbar.classList.toggle("off", s + apart + H > G.ground + H * .12); if (fr !== shown) mark();
  }
  /* where the top of an island's highest crag is seen, and how large a length of the world is there */
  function stand(c) { aside = c.lean === undefined ? lean(c.go) : c.lean; near = c.near || 1; }
  function spot(i, c) { stand(c); var p = place(i), sc = (c.f || FOCAL) / (p[1] - c.z); return [c.off + (p[0] - c.x) * sc, c.hz + (G.rim - (tops[i] || 200) * TALL - c.y) * sc, sc, p[1] - c.z]; }

  /* ---- for the gate, which has a window of its own and no page: this much and no more */
  if (!here) return {
    build: build, many: MANY, view: view, spot: spot, place: place, laid: function (w, h) { made = true; laid(w, h); return { m: M, f: FOCAL, r: RMAX, cloud: G.cloud, rim: G.rim, y0: G.y[0] }; },
    lean: lean, line: function (k) { return Math.max(5, (phone ? 3.6 : 4.3) * k) / k; },
    draw: function (s, t, c, on, k) { turn = on; at = (Math.round(on) % MANY + MANY) % MANY; give = 0; K = k; scene(s, t, c, 0); }, turned: function (v) { turn = v; }
  };

  /* ------------------------------------------------------- the page's own measures */
  var arts = $$(".isle"), tabs = $$(".tabs a"), names = $$(".names li"), hero = $("#above"), said = $(".said"), tall = $(".tall"), floor = $("#ground"), way = $(".walk"), stands = $$(".stand"), shown = 0, tabbar = $(".tabs"), came = root.classList.contains("came") && self.gateWay || null;
  function top(el) { var r = el.getBoundingClientRect(); return r.top + scrollY; }
  function measure() {
    var w = root.clientWidth; size(w, w < 900 ? Math.max(innerHeight, tall.offsetHeight) : innerHeight);
    K = Q * Math.min(devicePixelRatio || 1, 2, Math.sqrt(8e6 / (W * (H + 2 * M))));
    var art = arts[at], lays = $$(".lay", art), y = lays.map(top), mist = $(".mist", art); y.push(top(way));
    levels(y, top(mist) + mist.offsetHeight * .45, $(".l-open .say", art).getBoundingClientRect().height + parseFloat(getComputedStyle(lays[3]).paddingTop));
    beds(); order(); boxes(); sizes();
    cv.width = Math.round(W * K); cv.height = Math.round((H + 2 * M) * K); cv.style.width = W + "px"; cv.style.height = H + 2 * M + "px";
  }
  /* the walk passes the other rocks in the order of the ring, from the one the reader came down; the words
     stand in the document in that order too, so that the keyboard reaches them so */
  function order() {
    for (var k = 1; k < MANY; k++) way.appendChild(stands[(at + k) % MANY]);
    stands.forEach(function (e, j) { e.hidden = j === at; });
    G.ground = top(floor); G.hold = G.y[6] - H * .70; G.len = G.ground - G.y[6];
    G.stops = [].slice.call(way.children).filter(function (e) { return !e.hidden; }).map(function (e) { return top($(".say", e)) - H * .22; });
  }
  function walking() { return scrollY > G.hold + H * .06 && scrollY < G.ground; }
  /* in the walk a rock is brought to the front by going to its place on the page */
  function bring(i) {
    i = (i % MANY + MANY) % MANY; if (!walking()) return choose(i);
    var k = (i - at + MANY) % MANY; scrollTo({ top: k ? G.stops[k - 1] : G.hold });
  }
  /* where words stand, no wider than the words */
  function room(els) {
    var x0 = 1e6, y0 = 1e6, x1 = -1e6, y1 = -1e6, r = document.createRange();
    els.forEach(function (e) {
      r.selectNodeContents(e); var q = r.getBoundingClientRect(); if (!q.width) return;
      x0 = Math.min(x0, q.left); y0 = Math.min(y0, q.top + scrollY); x1 = Math.max(x1, q.right); y1 = Math.max(y1, q.bottom + scrollY);
    });
    return [x0 - 14, y0 - 10, x1 + 14, y1 + 10];
  }
  function kids(e) { return [].slice.call(e.children); }
  function boxes() {
    var h = kids($(".say", hero));
    words = [room(h.slice(0, 2)), room(h.slice(2)), room([$(".down", hero)])]
      .concat($$(".say", arts[at]).concat($$(".say", way)).concat([$(".say", floor), $(".others", floor), $(".all", floor), $(".how", floor), $(".foot", floor)]).map(function (e) { return room(kids(e)); }));
  }

  /* the names over the islands, each above its own highest crag */
  var CELL = [340, 110], tLab = null;
  function label(c, s) {
    var show = Math.max(0, Math.min(1, (c.go - .35) / .3)), lab = [];
    names.forEach(function (li, i) {
      var q = spot(i, c), o = G.names[i], y = q[1] + 6 + s;
      /* a name near the window's edge stands in from it as far as its own half, and goes out with its rock */
      var x = q[0] - Math.max(0, Math.min(o.w + 14, q[0] + o.w + 14 - W));
      var over = !phone && words[1] && x - o.w < words[1][2] + 6 && y - o.h < words[1][3] && y > words[1][1] && s < 1, on = show > .02 && !over && o.w;
      li.style.transform = "translate(" + x.toFixed(1) + "px," + y.toFixed(1) + "px)"; li.style.opacity = over ? 0 : show * ease(give); li.style.visibility = show && !over ? "" : "hidden"; li.classList.toggle("at", i === at);
      if (on) lab.push(x - CELL[0] / 2, y - s + M - CELL[1], x + CELL[0] / 2, y - s + M); else lab.push(0, 0, 0, 0);
    });
    var lo = 1e6, hi = -1e6; for (var q = 0; q < lab.length; q += 4) if (lab[q + 2] > lab[q]) { lo = Math.min(lo, lab[q + 1]); hi = Math.max(hi, lab[q + 3]); }
    c.nl = hi > lo ? MANY : 0; c.labY = [lo, hi]; c.lab = new Float32Array(lab);
  }
  /* the names once more, thick, as the shape the ruling keeps clear of */
  function sizes() {
    var cw = Math.round(CELL[0] * K), ch = Math.round(CELL[1] * K), cs = document.createElement("canvas"), x = cs.getContext("2d");
    cs.width = cw; cs.height = ch * MANY; x.scale(K, K); x.lineJoin = x.lineCap = "round"; x.textAlign = "center"; x.strokeStyle = "#fff";
    G.names = names.map(function (li, i) {
      var a = li.firstElementChild, foot = a.getBoundingClientRect().bottom, r = document.createRange(), w = 0, h = 0, y0 = i * CELL[1];
      [].forEach.call(a.children, function (e) {
        r.selectNodeContents(e); var q = r.getBoundingClientRect(), f = getComputedStyle(e); if (!q.width) return;
        x.font = f.fontWeight + " " + f.fontSize + " " + f.fontFamily; x.lineWidth = 11; w = Math.max(w, q.width / 2); h = Math.max(h, foot - q.top);
        x.strokeText(e.textContent, CELL[0] / 2, y0 + CELL[1] - (foot - q.top) + x.measureText(e.textContent).fontBoundingBoxAscent);
      });
      if (w) { x.lineWidth = 9; x.beginPath(); x.moveTo(CELL[0] / 2, y0 + CELL[1] - 24); x.lineTo(CELL[0] / 2, y0 + CELL[1] - 8); x.stroke(); }
      return { w: w, h: h };
    });
    if (tLab) gl.deleteTexture(tLab); tLab = tex(5, cw, ch * MANY, gl.RGBA8, gl.CLAMP_TO_EDGE, false);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, cs);
  }

  /* --------------------------------------------------------- when to draw */
  var rest = 0, pulled = false, asked = false, last = 0, lastS = -1, dirty = true, hand = null, busy = false, gaps = [];
  /* a chip that cannot keep up draws fewer dots and not fewer pictures: when
     half of sixteen pictures in a row come more than 21 ms after the one
     before, the plate loses a fifth of its dots a side, down to half. Only a
     picture that was asked for straight after another counts: every picture made
     for the reader asks once more, so that a pause is never taken for a slow chip */
  function keepUp(gap) {
    gaps.push(gap); if (gaps.length < 16) return;
    var half = gaps.sort(function (a, b) { return a - b; })[8]; gaps = [];
    if (half > 21 && Q > .5) { Q = Math.max(.5, Q * .8); measure(); dirty = true; }
  }
  function ask() { if (!asked) { asked = true; requestAnimationFrame(tick); } }
  function tick(now) {
    asked = false; if (document.hidden || !made) return;
    var gap = Math.max(0, now - last), dt = Math.min(.1, gap / 1000), s = Math.max(0, scrollY), moving = false; last = now;
    if (!hand && turn !== turnTo) { var d = turnTo - turn; turn += d * (1 - Math.exp(-dt * 8)); if (Math.abs(turnTo - turn) < .0008) turn = turnTo; moving = true; }
    var on = moving || !!hand || s !== lastS; if (on && busy) keepUp(gap); else gaps.length = 0; busy = on;
    if (give < 1) { give = Math.min(1, give + dt / .8); moving = true; }
    var airy = !still.matches && s < G.cloud + H * .6;
    if (airy) clock += dt;
    if (s !== lastS || moving || dirty || hand || airy) { draw(s, clock); lastS = s; dirty = false; }
    clearTimeout(rest); if (on || hand) ask(); else if (airy) rest = setTimeout(ask, 80);      // one timer, however many scrolls asked
  }
  addEventListener("keydown", function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || (e.key !== "ArrowLeft" && e.key !== "ArrowRight") || scrollY > G.ground) return;
    var i = (front() + (e.key === "ArrowRight" ? 1 : -1) + MANY) % MANY; bring(i); if (document.activeElement && document.activeElement.closest(".tabs")) tabs[i].focus({ preventScroll: true });
  });
  function choose(i, turnThere) {
    i = (i % MANY + MANY) % MANY; if (turnThere !== false) { var d = i - turnTo; d -= Math.round(d / MANY) * MANY; turnTo += d; }
    if (i !== at) { at = i; arts.forEach(function (a, j) { a.classList.toggle("at", j === i); }); order(); mark(); boxes(); said.textContent = tabs[i].textContent + ". " + $("h2", arts[i]).textContent; }
    if (still.matches) turn = turnTo; dirty = true; ask();
  }
  function mark() { shown = front(); $$(".others li").forEach(function (l, j) { l.classList.toggle("been", j === at); l.classList.toggle("then", j === (at + 1) % MANY); }); tabs.forEach(function (a, j) { a.classList.toggle("at", j === shown); if (j === shown) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current"); }); }

  /* the one gesture: take hold of the ring and turn it. At any depth the next
     island comes round at the same depth. */
  addEventListener("pointerdown", function (e) {
    var mouse = e.pointerType === "mouse";
    if (e.button || !e.isPrimary || !e.target.closest || (e.target.closest("a,button,summary,.ground") && !e.target.closest(".names")) || (mouse && e.target.closest(".say"))) return;
    pulled = false; hand = { x: e.clientX, y: e.clientY, from: turn, page: walking() ? scrollY : 0, id: e.pointerId, on: false, v: 0, t: e.timeStamp };
  });
  addEventListener("mousedown", function (e) { if (hand && !e.target.closest(".say")) e.preventDefault(); });
  /* where the rock in front stands on the screen for a turn of the ring: the hand
     holds that rock, so the ring turns by whatever keeps it under the hand */
  function across(t) { var had = turn, c = view(Math.max(0, scrollY)), p; aside = lean(c.go); turn = t; p = place(((Math.round(had) % MANY) + MANY) % MANY); turn = had; return c.off + p[0] * FOCAL / (p[1] - c.z); }
  function pull(dx) { var n = Math.max(1, Math.ceil(Math.abs(dx) / 8)), i, k; for (i = 0; i < n; i++) { k = (across(turn + .004) - across(turn - .004)) / .008; turn += dx / n / Math.min(k, -W * .12); } }
  addEventListener("pointermove", function (e) {
    if (!hand || e.pointerId !== hand.id) return; var dx = e.clientX - hand.x, dy = e.clientY - hand.y;
    if (!hand.on) {
      if (Math.abs(dx) < 5) { if (Math.abs(dy) > 12) hand = null; return; }
      if (Math.abs(dy) > Math.abs(dx)) { hand = null; return; }              // up and down is the page's
      hand.on = true; pulled = true; hand.was = hand.x; root.classList.add("turning");
    }
    /* in the walk the hand moves the page, and the page moves the ring: one rock for two thirds of the window */
    if (hand.page) { hand.was = e.clientX; scrollTo({ top: Math.max(G.hold, Math.min(G.stops[MANY - 2], hand.page - dx / W * 1.5 * (G.stops[1] - G.stops[0]))), behavior: "instant" }); return; }
    var was = turn; pull(e.clientX - hand.was); hand.was = e.clientX;
    hand.v = .7 * hand.v + .3 * (turn - was) / Math.max(1, e.timeStamp - hand.t) * 1000; hand.t = e.timeStamp; dirty = true; ask();
    var near = ((Math.round(turn) % MANY) + MANY) % MANY; if (near !== at) choose(near, false);
  });
  /* let go in the walk: the nearest place, or the next one if the hand went a fair way */
  function nearest(dx) {
    var k = 0, all = [G.hold].concat(G.stops); all.forEach(function (y, j) { if (Math.abs(hand.page - y) < Math.abs(hand.page - all[k])) k = j; });
    if (Math.abs(dx) > W * .08) k -= Math.sign(dx) * Math.max(1, Math.round(Math.abs(dx) / W * 1.5)); return Math.max(0, Math.min(MANY - 1, k));
  }
  function drop(e) { if (!hand || e.pointerId !== hand.id) return; if (hand.on && hand.page) bring(at + nearest(hand.was - hand.x)); else if (hand.on) { var f = Math.round(hand.from), d = turn - f, fast = Math.abs(hand.v) > .5 && hand.v * d > 0, to = Math.abs(d) > .16 || Math.abs(hand.was - hand.x) > W * .15 || fast ? f + (d < 0 ? -1 : 1) * Math.max(1, Math.round(Math.abs(d))) : f; turnTo = to; choose(to, false); } hand = null; root.classList.remove("turning"); ask(); }
  addEventListener("pointerup", drop); addEventListener("pointercancel", drop);

  function start() {
    arts[at].classList.add("at"); mark(); measure();
    tabs.concat($$(".names a")).forEach(function (a) {
      a.draggable = false; a.addEventListener("click", function (e) { e.preventDefault(); if (pulled) { pulled = false; return; } var i = +(a.getAttribute("data-i") || a.parentNode.getAttribute("data-i")); bring(i); });
    });
    /* a link the keyboard reaches brings its rock to the front, and in a low window stays in sight above the tabs */
    way.addEventListener("focusin", function (e) { var q = e.target; if (q.matches(":focus-visible")) scrollTo({ top: Math.max(G.stops[(stands.indexOf(q.closest(".stand")) - at + MANY) % MANY - 1], top(q) + q.offsetHeight + 90 - H) }); });
    $$('.next a,.others a').forEach(function (a) {
      a.addEventListener("click", function (e) {
        var i = arts.map(function (x) { return "#" + x.id; }).indexOf(a.getAttribute("href")); if (i < 0 || !root.classList.contains("on")) return; e.preventDefault();
        choose(i); turn = turnTo; var h = $("h2", arts[i]); h.tabIndex = -1; h.focus({ preventScroll: true }); scrollTo({ top: G.y[0], behavior: "instant" });
      });
    });
    addEventListener("scroll", ask, { passive: true });
    var late; addEventListener("resize", function () { clearTimeout(late); late = setTimeout(function () { if (phone && root.clientWidth === W && Math.abs(innerHeight - H) < 140) return; measure(); dirty = true; ask(); }, 80); });
    document.addEventListener("visibilitychange", function () { last = performance.now(); busy = false; dirty = true; ask(); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { measure(); dirty = true; ask(); });
    addEventListener("load", function () { measure(); dirty = true; ask(); });
    $$(".all", floor).forEach(function (d) { d.addEventListener("toggle", function () { measure(); dirty = true; ask(); }); });
    still.addEventListener("change", function () { measure(); dirty = true; ask(); });
    /* if the chip gives the drawing up, the page goes back to words on plain ground */
    cv.addEventListener("webglcontextlost", function () { made = false; root.classList.remove("on"); });
    /* an address that names an island opens on it, and so does one changed by hand */
    function named() { var i = arts.map(function (a) { return "#" + a.id; }).indexOf(location.hash); if (i >= 0 && i !== at) { choose(i); turn = turnTo; } }
    named(); addEventListener("hashchange", named);
    if (came) { give = 0; clock = came.t || 0; if (came.y) scrollTo({ top: G.y[0], behavior: "instant" }); }
    build(function () {
      made = true; measure(); made = false;
      var list = [[pCol, 0], [pTop, 0], [pSea, 0], [pSky, 0], [pFloor, G.meet], [pHole, G.meet]];
      (function next() {
        if (list.length) { var q = list.shift(); only = q[0]; draw(q[1], 0); gl.flush(); setTimeout(next, 0); return; }
        only = null; made = true; dirty = true; ask(); holder.classList.add("up"); if (came) root.classList.add("here");
      }());
    });
    window.isles = { front: function () { var c = view(deep(Math.max(0, scrollY))), n = ((Math.round(turn + walked) % MANY) + MANY) % MANY, p = place(n); return { i: n, x: c.off + p[0] * FOCAL / (p[1] - c.z) }; }, frames: function () { return count; }, dots: function () { return K; }, late: keepUp, draw: function (s, t, g) { var had = give; if (g !== undefined) give = g; draw(s, t || 0); give = had; gl.finish(); }, gl: gl, geo: G, choose: choose, walk: function (p) { var s = deep(p); return { s: s, n: walked }; }, cost: function (s, n) { var a = performance.now(), i, px = new Uint8Array(4); for (i = 0; i < n; i++) { draw(s, i * .01); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); } return (performance.now() - a) / n; } };
  }
  start();
  }
  if (!here) { self.islands = islands; return; }
  var cv = document.getElementById("plate"), gl = cv.getContext("webgl2", { alpha: false, antialias: (devicePixelRatio || 1) < 1.5, depth: true, stencil: false, powerPreference: "high-performance" });
  if (!gl || !gl.getExtension("EXT_color_buffer_float") || !CSS.supports("grid-template-rows", "subgrid")) return;   // the page reads as it is
  document.documentElement.classList.add("on");
  islands(gl, JSON.parse(document.getElementById("isles").textContent), cv);
}());
