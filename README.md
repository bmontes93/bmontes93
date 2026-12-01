<p align="center">
  <img src="./assets/hero-thekerdruid.jpg" width="100%" alt="Bryan Montes — Thekerdruid" />
</p>

<div align="center">
  <h1>Bryan Montes &nbsp;·&nbsp; Thekerdruid</h1>
  <p>
    <b>Senior Full Stack &amp; Systems Engineer</b><br/>
    Construyo motores de inferencia IA acelerados por GPU, sistemas cuantitativos ML y productos web 3D de baja latencia.
  </p>
  <p>
    <a href="https://bmontesdev.me"><b>bmontesdev.me</b></a>
    &nbsp;&nbsp;·&nbsp;&nbsp;
    <a href="https://www.linkedin.com/in/bmontesdev/"><b>LinkedIn</b></a>
    &nbsp;&nbsp;·&nbsp;&nbsp;
    <a href="mailto:bmontesr930620@gmail.com"><b>bmontesr930620@gmail.com</b></a>
    &nbsp;&nbsp;·&nbsp;&nbsp;
    <a href="https://github.com/bmontes93/bmontes93/actions/workflows/readme-ci.yml"><b>CI Verificado</b></a>
    &nbsp;&nbsp;·&nbsp;&nbsp;
    <code>UTC-5</code>
  </p>
</div>

<br/>

## Vitrina de Productos — Casos de Estudio

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="https://github.com/bmontes93/EXON-FACE">
        <img src="./assets/showcase-exon-face.jpg" width="100%" alt="EXON-FACE — Visión Artificial y Restauración Generativa" />
      </a>
      <br/><br/>
      <b>01 · EXON-FACE</b> &nbsp;—&nbsp; <a href="https://github.com/bmontes93/EXON-FACE"><b>Ver código →</b></a>
      <br/><br/>
      <b>Problema:</b> La restauración facial generativa en pipelines estándar introduce latencias altas y artefactos fuera del rostro.<br/>
      <b>Arquitectura:</b> Pipeline determinista con <code>InsightFace</code>, segmentación semántica <code>BiSeNet</code> y <code>CodeFormer / GFPGAN</code> cuantizado en <code>ONNX Runtime CUDA FP16</code>.<br/>
      <b>Impacto:</b> Inferencia estable en <b>11.42 ms/frame (87.5 FPS)</b> con <code>mIoU 0.992</code> y despliegue reproducible en Docker.
    </td>
    <td width="50%" valign="top">
      <img src="./assets/showcase-ml-engine.jpg" width="100%" alt="Motor Predictivo ML & Value-Betting" />
      <br/><br/>
      <b>02 · Motor Predictivo ML &amp; Value-Betting</b> &nbsp;—&nbsp; <code>Producción Activa</code>
      <br/><br/>
      <b>Problema:</b> Detectar ineficiencias reales de mercado antes del cierre de cuotas exige ingesta multifuente y recalibración continua.<br/>
      <b>Arquitectura:</b> Orquestación distribuida en <code>Celery + Redis</code> con ventanas progresivas (<code>T-24h</code> a <code>T-55m</code>), scraping asíncrono con <code>Playwright</code> y ensamble <code>XGBoost + LightGBM</code>.<br/>
      <b>Impacto:</b> Actualización Bayesiana automática y disparo de señales <b>+EV en &lt;420 ms</b> tras alineaciones confirmadas.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="https://github.com/bmontes93/quantslot-sdk">
        <img src="./assets/showcase-quantslot.jpg" width="100%" alt="quantslot-sdk — Motor Estocástico Monte Carlo" />
      </a>
      <br/><br/>
      <b>03 · quantslot-sdk</b> &nbsp;—&nbsp; <a href="https://github.com/bmontes93/quantslot-sdk"><b>Ver código →</b></a>
      <br/><br/>
      <b>Problema:</b> Validar RTP teórico, volatilidad y mecánicas complejas de cascada requiere millones de simulaciones auditables sin sesgo.<br/>
      <b>Arquitectura:</b> SDK modular en <code>TypeScript / Node.js</code> con generador criptográfico <code>CSPRNG</code> (estándar GLI-19) y matrices dinámicas <code>Cluster-Pay 5×5</code>.<br/>
      <b>Impacto:</b> Throughput sostenido de <b>1.42M giros/seg</b> con convergencia verificada sobre <b>10⁷ tiradas</b> (<code>σ = 0.0018</code>).
    </td>
    <td width="50%" valign="top">
      <img src="./assets/showcase-tahuagym.jpg" width="100%" alt="TAHUAGYM 3D — Arquitectura WebGL y SSR" />
      <br/><br/>
      <b>04 · TAHUAGYM 3D</b> &nbsp;—&nbsp; <code>Producción Activa</code>
      <br/><br/>
      <b>Problema:</b> Las experiencias web con escenas 3D suelen sacrificar SEO, tiempo de carga inicial y fluidez en dispositivos móviles.<br/>
      <b>Arquitectura:</b> Híbrido <code>Next.js 15 App Router (SSR/SSG)</code> + <code>Three.js / React Three Fiber</code> con carga diferida de geometrías y presupuestos estrictos de draw calls.<br/>
      <b>Impacto:</b> Renderizado fluido a <b>60 FPS</b> manteniendo <b>Lighthouse 98 Performance / 100 Accessibility / 100 SEO</b>.
    </td>
  </tr>
</table>

<br/>

<details>
<summary><b>Explorar otros sistemas en producción y herramientas de ingeniería (5 proyectos adicionales)</b></summary>

<br/>

| Sistema | Stack Principal | Resumen de Ingeniería | Acceso |
| :--- | :--- | :--- | :---: |
| **Telegram SaaS Suite** | Python · aiogram 3 · FastAPI · PostgreSQL · Redis · Docker | Ecosistema de 3 bots concurrentes con validación de pagos por FSM, retención con APScheduler y campañas segmentadas. | `Enterprise` |
| **ALL-DAY SaaS** | Next.js 15 · React 19 · TypeScript · Prisma · Culqi · Pusher | Plataforma de reservas con pagos divididos (50% anticipo), verificación de identidad y Push vía Service Workers. | `Producción` |
| **CALC101NG** | FastAPI · SymPy · React 19 · TypeScript · MathLive · Docker | Motor asíncrono de cálculo simbólico paso a paso con editor matemático WYSIWYG y graficación 2D. | [**Código**](https://github.com/bmontes93/CALC101NG) |
| **GEST E-Commerce** | TypeScript · React · FastAPI · Docker Compose · JWT | Arquitectura de comercio electrónico en microservicios desacoplados con JWT y rotación de sesiones. | [**Código**](https://github.com/bmontes93/GEST-E-COMERCE) |
| **Hide-Clone-USB** | PowerShell · Robocopy (32 Hilos) · Windows Event Triggers | Servicio silencioso accionado por eventos del kernel (`DriverFrameworks`), cero CPU en reposo y sincronización multihilo. | [**Código**](https://github.com/bmontes93/Hide-Clone-USB) |

</details>

<br/>

## Pulso de Ingeniería en Vivo

Generado directamente desde `api.github.com/graphql` por [scripts/generate_telemetry.py](./scripts/generate_telemetry.py) y actualizado automáticamente por CI.

<p align="center">
  <img src="./assets/activity-pulse.svg" width="100%" alt="Pulso de Ingeniería en Vivo — GitHub GraphQL" />
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/bmontes93/bmontes93/output/github-contribution-grid-snake-dark.svg" width="100%" alt="Actividad de Contribuciones" />
</p>

---

<p align="center">
  Disponible para roles <b>Senior Full Stack Engineer</b>, <b>Tech Lead</b> y consultoría en <b>Inferencia IA / Sistemas de Alta Concurrencia</b> (Remoto Internacional · UTC-5).<br/>
  <a href="https://bmontesdev.me"><b>Portafolio</b></a> &nbsp;·&nbsp; <a href="https://www.linkedin.com/in/bmontesdev/"><b>LinkedIn</b></a> &nbsp;·&nbsp; <a href="mailto:bmontesr930620@gmail.com"><b>Contacto Directo</b></a>
</p>
