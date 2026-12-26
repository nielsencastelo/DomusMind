# Ligar luzes e tomadas pelo Domus, inclusive Sonoff

O Domus fala com o Home Assistant, e o Home Assistant fala com a Sonoff. A Alexa e o app eWeLink continuam funcionando.

**Caminho normal:** abra **Automação** no painel e siga os três passos. O Domus liga, conecta e configura o Home Assistant: [como funciona](../casa/README.md).

Sonoff: em **3. Adicionar aparelhos**, escolha **Sonoff (eWeLink)** e entre com o usuário e a senha do app. Se o app do celular pedir login de novo,
compartilhe os aparelhos, no eWeLink, com uma segunda conta e use essa conta aqui.

<details>
<summary>Fazer à mão</summary>

## 1. Ligar o Home Assistant

Na pasta do projeto:

```powershell
.\INICIAR.bat -Casa
```

Abra <http://localhost:8123> e espere cerca de um minuto na primeira vez. Crie sua conta: ela fica só neste computador.
Já tem um Home Assistant? Pule esta etapa e ajuste `HA_URL` em `studio/.env`.

## 2. Ligar a Sonoff

1. No Home Assistant: **Configurações → Dispositivos e serviços → Adicionar integração → Sonoff**.
2. Entre com o usuário e a senha do app **eWeLink**. Telefone ou e-mail, igual ao app; confira o país.
3. Procure a luz em **Dispositivos** e teste o botão ali. Se não ligar pelo Home Assistant, também não vai ligar pelo Domus.

O app do celular pode pedir login de novo. Nesse caso, compartilhe os aparelhos, no eWeLink, com uma segunda conta e use essa
conta no Home Assistant.

## 3. Dar acesso ao Domus

1. No Home Assistant, clique no seu nome → **Segurança → Tokens de acesso de longa duração → Criar token**. Copie. É uma senha.
2. No painel do Domus, em **Automação**, cole em **Token do Home Assistant** e salve.
3. Clique em **Buscar no Home Assistant**, escolha a luz e dê um nome curto, como `Luz`, e o cômodo, como `Escritório`. Confirme em
   **Autorizar**.
4. Em **Assistente**, marque **Permitir ligar e desligar as entidades autorizadas** e salve.

</details>

## 4. Falar

| Diga ou digite na Central | Resultado |
|---|---|
| "Ligue a luz do escritório" ou "Quero ligar a luz do escritório" | liga e confirma o estado |
| "Apague a luz" | desliga |
| "Agora desliga", "liga ela de novo", "ela está ligada?" | continua com o último aparelho citado, por alguns minutos |
| "A luz está ligada?" | consulta |

Não precisa dizer o nome inteiro: "luz do escritório" serve a "Interruptor escritório Luz". Se houver mais de um possível, ele pergunta qual.

Um aparelho por pedido. Portas, portões, fechaduras e alarmes são recusados. Não use com aquecedor, bomba ou equipamento que
não possa desligar.

## Esqueci a senha do Home Assistant

Na pasta do projeto: `powershell -ExecutionPolicy Bypass -File .\NOVA-SENHA-CASA.ps1`. Troca só a senha e reinicia o Home Assistant; contas, marcas e aparelhos ficam.
**Não** use `docker compose down -v`: apaga tudo. Vale só para o Home Assistant do Docker deste computador.

## Problemas

| O Domus responde | O que fazer |
|---|---|
| "Ainda não estou ligado a nenhum aparelho" | etapa 3, item 3, com **Permitir ligar e desligar por voz** marcado |
| "Ligar e desligar está desativado" | etapa 3, item 4 |
| "Não encontrei esse aparelho" | use um dos nomes que ele citou |
| "aparece indisponível" | Sonoff sem Wi-Fi ou fora do eWeLink |
| "O Home Assistant não aceita mais este acesso" | em **Automação**, clique em **Entrar no Home Assistant** |
| "Falha de rede" | Home Assistant desligado: repita a etapa 1 |
