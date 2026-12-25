# Decisões

## 25/12/2026 · Histórico de eventos

| Decisão | Por quê |
|---|---|
| Ler do Frigate por HTTP a cada 30 s | Reaproveita um serviço mantido; dispensa MQTT |
| Formato conferido no código do Frigate 0.18.4 | `after` é exclusivo e a ordem crescente evita perda entre páginas |
| Reler os últimos 10 minutos e os eventos sem fim, até 24 h | Eventos chegam atrasados e são revistos |
| Cobertura por câmera, medida pelas leituras | Permite dizer "não sei" |
| Intervalo de até 2 minutos entre leituras conta como contínuo | Tolera uma falha sem declarar buraco |
| Interpretação por regras, sem modelo | Funciona sem GPU nem internet e não inventa |
| Área pelo cadastro de cômodos | Sem segunda lista de câmeras |
| Tabela própria para os ajustes | `/config` fica aberta com `AUTH_REQUIRED=false` |
| Sem busca semântica | Filtro por área, tipo e horário basta; não há ganho medido |

**LLM Vision, avaliado e adiado:** as descrições são texto livre, podem citar pessoas e trazer instruções. Entraria como outra fonte, com autorização própria.

## Limites

- 🔴 Não testado com Frigate real, nem com o Celery no Docker.
- 🟡 "Cobertura completa" quer dizer que a câmera estava registrando, não que o detector viu tudo.
- 🟡 Reiniciar o worker por mais de 2 minutos deixa o período como incompleto, mesmo que o Frigate tenha continuado.
- 🟡 Contagens são de detecções, não de pessoas ou animais diferentes.
- 🟡 Um evento apagado no Frigate continua aqui até vencer.
- 🟡 Só uma casa coleta (`EVENTS_HOME`). Horários como "às 15h" e "semana passada" viram pergunta.
