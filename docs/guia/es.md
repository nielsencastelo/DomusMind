# Domus: de cero a la primera conversación

Domus es un asistente que funciona en tu computadora: conversa por voz, describe lo que muestra la cámara y enciende luces y
enchufes. Reserva unos 20 minutos, casi todos de descarga.

## Necesitas

- Windows 10 u 11, o Linux, con 8 GB de memoria o más.
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) instalado y abierto. En Linux, Docker Engine con Compose.
- Chrome o Edge, micrófono y, si quieres, webcam.
- Una clave de Gemini, creada en <https://aistudio.google.com/apikey>. El uso sigue la cuota y el precio de Google.

¿Prefieres no usar la nube? Usa [Ollama](https://ollama.com) con un modelo que entienda imágenes, como `qwen3.5:4b`. Para conversar
por voz sin internet, sigue la [guía de IA local](../ia/README.md), en inglés.

## 1. Iniciar

1. Descarga el proyecto y extráelo en una carpeta.
2. En Windows, haz doble clic en **INICIAR.bat**. Si Windows avisa que el archivo es desconocido, revisa que venga de la fuente
   correcta y elige **Más información → Ejecutar de todas formas**. En Linux: `bash iniciar.sh`.
3. El panel se abre solo, ya con acceso. En Linux, pega el `ADMIN_TOKEN` del archivo `studio/.env`.

El idioma está arriba a la derecha y vale para las pantallas, las respuestas y la voz.

## 2. Elegir la IA

Pega la clave de Gemini en el aviso que aparece en **Inicio** y haz clic en **Probar y usar**. Marca la opción de fotos si quieres que
vea la cámara.

## 3. Conversar

Haz clic en **Conversar por voz**, permite micrófono y cámara y espera "Escuchando". Prueba:

- "¿Qué estás viendo?"
- "¿Por qué el cielo es azul?"
- "Terminar conversación"

## 4. Luces y enchufes (opcional)

1. En PowerShell, en la carpeta del proyecto: `.\INICIAR.bat -Casa`. En Linux: `bash iniciar.sh --casa`. Esto inicia también Home
   Assistant.
2. En <http://localhost:8123>, crea una cuenta, que queda solo en tu computadora.
3. **Ajustes → Dispositivos y servicios → Añadir integración**. Elige la marca. Para Sonoff, entra con la cuenta de la app eWeLink.
   Prueba el aparato allí mismo.
4. Haz clic en tu nombre → **Seguridad → Tokens de acceso de larga duración → Crear token**. Cópialo. Los de `studio/.env` no sirven.
5. En Domus, en **Automatización**, pega el token y guarda. Haz clic en **Buscar en Home Assistant**, elige el aparato, ponle un nombre
   corto y la habitación, como `Luz` y `Oficina`, y autorízalo.
6. En **Asistente**, marca **Permitir encender y apagar los aparatos autorizados** y guarda.

Di "Enciende la luz de la oficina" y después "Ahora apágala".

## 5. Alexa (opcional, avanzado)

Requiere un sitio o servidor propio, y la skill está solo en portugués de Brasil. Mira la [guía de Alexa](../alexa/README.md), en
inglés.

## Problemas comunes

| Síntoma | Qué hacer |
|---|---|
| INICIAR menciona Docker | abre Docker Desktop, espera a que esté listo y ejecútalo de nuevo |
| "Google rechazó esa clave" | copia la clave completa, sin espacios |
| "devolvió 429" | la cuota de la clave se agotó por ahora |
| No sale de "Escuchando" | elige otro micrófono y revisa el permiso del navegador |
| "Home Assistant rechazó el token" | crea el token en Home Assistant, punto 4 |
| Otro problema | **Diagnóstico → Verificar ahora** |

## Conviene saber

- Con Gemini, tus preguntas, el audio y las fotos pedidas van a Google. Domus no guarda fotos ni audio en disco.
- Cada persona debe usar su propia clave y su computadora. No publiques el panel en internet ni compartas `studio/.env`.
- La IA se equivoca. No la uses para seguridad, salud o aparatos que no puedan encenderse o apagarse por error.
- Para apagar: en la carpeta `studio`, `docker compose stop`. Si lo iniciaste con `RODAR-WSL.ps1`, usa en PowerShell, en la carpeta del proyecto, `.\RODAR-WSL.ps1 -Parar`; la base de datos sigue encendida en Docker, y el primer comando la apaga también.
- Al actualizar, conserva `studio/.env`: abre tu configuración.
