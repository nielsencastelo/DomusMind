import hashlib
import json
import os
import urllib.error
import urllib.request
from urllib.parse import urlsplit


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def say(text, end=False):
    speech = {"type": "PlainText", "text": text}
    result = {"outputSpeech": speech, "shouldEndSession": end}
    if not end:
        result["reprompt"] = {
            "outputSpeech": {
                "type": "PlainText",
                "text": "Diga verifique a câmera, resultado, pergunte ou sair.",
            }
        }
    return {"version": "1.0", "response": result}


def handler(event, context):
    sys = event["context"]["System"]
    device = hashlib.sha256(sys["device"]["deviceId"].encode()).hexdigest()
    if sys["application"]["applicationId"] != os.environ["SKILL_ID"]:
        raise PermissionError("skill")
    req = event["request"]
    if req["type"] == "SessionEndedRequest":
        return {"version": "1.0", "response": {}}
    if device not in os.environ.get("ALLOWED_DEVICES", "").split(","):
        print("Dispositivo pendente", device)
        return say("Este aparelho ainda não foi autorizado.", True)
    intent = req.get("intent", {})
    name = intent.get("name")
    if name in ("AMAZON.CancelIntent", "AMAZON.StopIntent"):
        return say("Até logo.", True)
    action = {
        "EntradaIntent": "camera",
        "CameraPerguntaIntent": "camera",
        "ResultadoIntent": "result",
        "PerguntaIntent": "ask",
    }.get(name)
    if not action:
        return say(
            "Domus pronto. Diga verifique a câmera ou pergunte seguido da sua pergunta."
        )
    question = (
        intent.get("slots", {}).get("pergunta", {}).get("value", "")
        if action in ("camera", "ask")
        else ""
    )
    payload = dict(action=action, device=device, question=question[:400])
    if req.get("requestId"):
        payload["request_id"] = hashlib.sha256(req["requestId"].encode()).hexdigest()
    body = json.dumps(payload).encode()
    try:
        url = os.environ["VOICE_URL"]
        if urlsplit(url).scheme != "https" or urlsplit(url).path != "/voice":
            raise ValueError()
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + os.environ["VOICE_TOKEN"],
            "CF-Access-Client-Id": os.environ["CF_ID"],
            "CF-Access-Client-Secret": os.environ["CF_SECRET"],
        }
        call = urllib.request.Request(url, data=body, headers=headers)
        with urllib.request.build_opener(NoRedirect()).open(call, timeout=5) as resp:
            speech = json.loads(resp.read(8192))["speech"]
            if not isinstance(speech, str) or not speech.strip():
                raise ValueError()
            return say(speech[:600])
    except urllib.error.HTTPError as exc:
        # Só o código: corpo, URL e cabeçalhos podem conter credencial ou dado da casa.
        print("Ponte recusou", exc.code)
        if exc.code == 403:
            return say("O Domus não autorizou este pedido. Confira o painel.")
        return say("Não obtive resposta do Domus. Tente consultar o resultado.")
    except Exception as exc:
        print("Falha na ponte", type(exc).__name__)
        return say("Não obtive resposta do Domus. Tente consultar o resultado.")
