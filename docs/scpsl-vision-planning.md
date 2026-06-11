# SCP:SL Vision Mapper — Planificación inicial

## Objetivo

Construir un sistema de visión computacional que analice gameplay de SCP: Secret Laboratory en tiempo real y construya un mapa topológico del recorrido del jugador, identificando tipos de sala y las conexiones entre ellas.

El resultado es un grafo que representa la ruta recorrida: nodos como tipos de sala (pasillo recto, curva, cruce, 914, checkpoint) y aristas como transiciones entre ellos con la dirección tomada.

---

## Qué se construye y qué no

El mapa es **topológico**, no métrico. No se estiman distancias ni coordenadas absolutas. Se sabe que después del nodo A girando a la derecha hay un nodo B de tipo T-junction. Eso es suficiente para orientarse en SCP:SL y evita los problemas de drift acumulado de odometría visual.

---

## Por qué no odometría visual pura

Estimar trayectoria métrica desde un stream FPS es Visual SLAM. En SCP:SL los pasillos son geométricamente repetitivos y visualmente casi idénticos, lo que provoca fallos en el feature matching y drift que se acumula rápidamente. El mapa topológico resuelve el mismo problema práctico sin esa complejidad.

---

## Clases de nodo objetivo

Fase inicial en Light Containment Zone:

| Clase | Descripción |
|---|---|
| `LczStraight` | Pasillo recto |
| `LczCurve` | Esquina / curva |
| `LczTCross` | Bifurcación en T |
| `LczCrossing` | Cruce de 4 vías |
| `Lcz914` | Sala con la máquina 914 |
| `LczCheckpointA / B` | Checkpoints con reja metálica |

Se amplía a HCZ y EZ en fases posteriores.

---

## Stack técnico

| Componente | Tecnología |
|---|---|
| Plugin de logging | C# con EXILED (framework de plugins para SCP:SL dedicated server) |
| Captura de pantalla | Python + `mss` |
| Sincronización | Timestamps compartidos entre log del servidor y captura |
| Clasificador base | PyTorch — ResNet18 o EfficientNet-B0 fine-tuneado |
| Detección de transiciones | OpenCV — diferencia entre frames consecutivos |
| Estimación de dirección de giro | Optical flow en el momento de la transición |
| Renderizado del grafo | NetworkX + matplotlib o visualización en tiempo real con Pygame |

---

## Estrategia de dataset

### Por qué servidor local

EXILED expone un enum `RoomType` que clasifica exactamente el tipo de sala en la que está el jugador en cada momento. El servidor sabe la clase, el script de captura lee esa clase y guarda el frame con la etiqueta ya asignada. Cero etiquetado manual.

### Plugin EXILED — datos a logear

Cada N milisegundos:

```
timestamp | RoomType | pos_x | pos_y | pos_z | rotation_y
```

Eventos adicionales: cambio de sala del jugador para detectar transiciones con precisión.

### Script de captura Python

Captura de pantalla del cliente sincronizada con el log del servidor por timestamp. Los frames se guardan directamente en la estructura esperada por `ImageFolder` de torchvision:

```
dataset/
  LczStraight/
    frame_00001.jpg
    frame_00002.jpg
  LczCurve/
    ...
  Lcz914/
    ...
```

### Limpieza automática del dataset

Los frames de transicion entre salas se descartan porque son ambiguos. Los frames oscuros se descartan si no hay visibilidad suficiente. Los frames de bajo detalle por Laplaciano ya no se tiran automaticamente: si superan un minimo de usabilidad se guardan etiquetados en `data/dataset_noisy/` para poder entrenar limpio primero y hacer fine-tuning realista despues.

---

## Pipeline de inferencia

```
Frame actual
    │
    ├─► Clasificador CNN ──► RoomType actual
    │
    └─► Diferencia con frame anterior
            │
            ├─ Si diff.mean() > umbral ──► Transición detectada
            │                                   │
            │                                   ├─► Optical flow ──► Dirección (izq / recto / dcha)
            │                                   └─► Añadir arista al grafo
            │
            └─ Si no ──► Continúa en nodo actual
```

---

## Plan de contingencia: red siamesa

Si el clasificador base entrenado en servidor local no generaliza bien a partidas reales (domain gap por jugadores, efectos visuales, apagones de SCP-079), se entrena una red siamesa sin etiquetado adicional.

### Por qué funciona sin etiquetado

- Pares positivos: dos frames del mismo `RoomType` del dataset del servidor
- Pares negativos: frames de `RoomType` distintos
- La red aprende similitud visual en lugar de clases absolutas
- En producción se compara el embedding del frame actual contra prototipos de cada clase

Esto hace el modelo robusto a variaciones de iluminación y oclusiones sin necesidad de etiquetar partidas reales.

---

## Fases de implementación

### Fase 1 — Infraestructura de datos
- Montar servidor local SCP:SL con EXILED
- Desarrollar plugin de logging mínimo
- Desarrollar script de captura sincronizada con limpieza automática
- Generar dataset inicial con recorridos en LCZ

### Fase 2 — Clasificador base
- Entrenar ResNet18 / EfficientNet-B0 con el dataset
- Evaluar en servidor local
- Analizar qué clases confunde el modelo

### Fase 3 — Pipeline de grafo
- Implementar detección de transiciones con diferencia de frames
- Implementar estimación de dirección con optical flow
- Construir y renderizar el grafo en tiempo real

### Fase 4 — Validación en partida real
- Probar el pipeline completo en partidas normales
- Medir tasa de error por clase
- Decidir si el domain gap justifica la red siamesa

### Fase 5 (condicional) — Red siamesa
- Entrenar con pares generados automáticamente del dataset del servidor
- Sustituir o complementar el clasificador base
- Re-evaluar en partidas reales

---

## Riesgos conocidos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Apagones de SCP-079 | Clasificador falla en oscuridad total | Detectar frame oscuro y marcar como baja confianza |
| Pasillos genéricos visualmente similares | Confusión entre Straight / Curve en ciertos ángulos | Aumentar datos de esas clases, data augmentation agresivo |
| Latencia de captura y logging | Desincronización timestamp | Buffer de sincronización con tolerancia de ±100ms |
| Domain gap en partidas reales | Modelo no generaliza | Red siamesa en Fase 5 |
