# radio-shams

Radioastronomia em casa: um Raspberry Pi 3B com um RTL-SDR v3 e um upconverter SpyVerter
escutando as tempestades de rádio de **Júpiter** (ligadas à lua Io) e as explosões de rádio
do **Sol**, na faixa de 17 a 25 MHz.

## Agradecimento

Este projeto é baseado no projeto **"Radio astronomy with RTL-SDR, Raspberry Pi and Amazon AWS IoT"**
de **Mario Cannistrà**, a quem agradeço por ter publicado o trabalho e o código:

- artigo: <https://www.hackster.io/mariocannistra/radio-astronomy-with-rtl-sdr-rpi-and-amazon-aws-iot-45b617>
- código original: <https://github.com/mariocannistra/radio-astronomy-fftw> (licença MIT)

A previsão das tempestades Júpiter-Io (`radioshams/predict.py`) é um port do `raforpi.py` dele, que por sua vez
porta o programa QBasic do [Space Academy](http://www.spaceacademy.net.au/spacelab/projects/jovrad/jovrad.htm).
O aviso de copyright do Mario está mantido no `LICENSE`.

O que mudou em relação ao original: Python 3, `rtl_power` (do pacote `rtl-sdr`, sem compilar nada),
tudo guardado e visto localmente no Pi (sem AWS, sem certificados nem chaves) e um serviço systemd
que observa sozinho quando Júpiter está acima do horizonte e o Sol abaixo.

## Como funciona

```
antena 20 MHz -> SpyVerter (+120 MHz) -> RTL-SDR v3 -> Raspberry Pi 3B
                                                       |- rtl_power: 137-145 MHz = 17-25 MHz
                                                       |- espectrograma PNG a cada 30 min
                                                       |- previsão Júpiter-Io (5 dias)
                                                       '- página web em http://<ip-do-pi>:8080
```

- **Observação**: blocos de 30 minutos com `rtl_power` (bins de 2 kHz, integração de 1 s).
  O offset de 120 MHz do upconverter é somado na sintonia e subtraído no gráfico.
- **Espectrograma**: tempo × frequência, com a resposta do receptor removida (cada frequência menos a sua
  mediana), de modo que as explosões aparecem como manchas claras e as emissoras viram linhas finas.
- **Previsão**: CML III (longitude central de Júpiter) e fase de Io a cada 15 min, só quando Júpiter está
  acima do horizonte e o Sol abaixo em Cedro; agrupada em janelas por noite, em horário local,
  com a altura máxima de Júpiter e o horário do Sol de cada dia. Fontes A, B, C, Io-A, Io-B e Io-C.
- **Página local**: os espectrogramas mais recentes e a previsão, atualizada a cada bloco.

## Hardware

| Item | Observação |
|---|---|
| Raspberry Pi 3B | Raspberry Pi OS Bookworm ou mais novo, fonte de 5 V 2,5 A |
| RTL-SDR v3 | no USB do Pi |
| Airspy SpyVerter | offset de 120 MHz; precisa de alimentação: USB (R2) ou bias-tee do RTL-SDR (veja abaixo) |
| Antena | dipolo de 20,1 MHz (desenho abaixo) |

O SpyVerter não funciona sem alimentação. O R2 tem entrada micro-USB: ligue numa porta USB do Pi.
Outra opção é o bias-tee do RTL-SDR v3 (4,5 V pelo próprio coaxial): `rtl_biast -b 1` (driver do RTL-SDR Blog).
Com um Nooelec Ham It Up, troque `upconverter_hz` para 125000000 no `config.toml`.

Dica: mantenha o Pi longe da antena; fontes chaveadas geram ruído em HF.

## Antena: dipolo de 20,1 MHz

![Dipolo de 20,1 MHz](docs/dipole-20m.png)

Dois braços de 3,55 m (corte em 3,70 m), fio no sentido leste-oeste a ~3,7 m do chão, choke 1:1 no centro
e coaxial RG-6 de 75 ohms até o SpyVerter. Longe da casa, de fios de energia e do Pi.
Um fio curto (1 m) capta quase nada em 20 MHz: o espectro fica só com o ruído do receptor.

### Como prender o fio nos isoladores

![Fixação do fio nos isoladores](docs/dipole-ends.png)

Use cabo flexível de cobre de 1,5-2,5 mm² com capa preta, e nunca dê nó no fio: com o vento, ele quebra
na dobra. O fio passa pelo furo do isolador, volta, e o rabicho de 10-15 cm é enrolado nele mesmo
(5-8 voltas), travado com fita ou abraçadeira. A medida do braço vai do furo do isolador central até o furo
do isolador da ponta. Para encurtar no ajuste, puxe mais fio pelo furo em vez de cortar. No centro, a volta
segura a força e a solda fica folgada. A corda vai presa ao isolador com um nó lais de guia.

Os desenhos são gerados por `python3 tools/dipole.py docs/dipole-20m.svg` e
`python3 tools/dipole_ends.py docs/dipole-ends.svg`.

## Gerador de teste (burst_sim)

O `burst_sim/burst_sim.ino` transforma o Nano + AD9850 do WTS num gerador de sinais de teste, para
conferir a cadeia toda (SpyVerter → RTL-SDR → Pi → espectrograma → página) sem depender do céu.
O programa se repete a cada 4 minutos:

| Tempo | Sinal | Como aparece |
|---|---|---|
| 0-60 s | marcador fixo em 21,000 MHz | linha horizontal em 21 MHz |
| 60-120 s | "Sol": varredura de 25 para 17 MHz | linha inclinada descendo |
| 120-180 s | "Júpiter": pulsos de 0,5-2 s num arco 24 → 19 → 24 MHz | pontos formando um arco |
| 180-240 s | silêncio | só ruído |

Pelo monitor serial (9600 baud), uma letra + Enter: `c` ciclo, `m` marcador, `s` Sol, `j` Júpiter, `o` desliga.

Prévia (simulada) do espectrograma:

![Prévia do burst_sim](docs/burst_sim_preview.png)

**Não é um transmissor.** 17-25 MHz não é faixa de radioamador da classe C: nunca ligue antena no AD9850.
Duas formas de levar o sinal ao SpyVerter:

1. **Carga de 50 ohms (mais simples):** a saída Sine Out 2 do AD9850, com o capacitor de 100 nF do WTS,
   vai a uma carga fantasma de 50 ohms. O fio curto do SpyVerter fica a alguns centímetros dela e capta
   só o vazamento. Aproxime ou afaste o fio para ajustar o nível.
2. **Atenuador resistivo (nível conhecido, ~-70 dBm):**

```
Sine Out 2 --100 nF--2,2 k--+--2,2 k--+------ vivo do coaxial --> SpyVerter (entrada HF)
                            |         |
                           47 ohm    47 ohm
                            |         |
GND do AD9850 --------------+---------+------ malha do coaxial
```

   Fios curtos, resistores de 1/4 W comuns. Se o sinal ficar fraco, troque o segundo 2,2 k por 470 ohms.

Para voltar ao beacon WSPR, grave de novo o `WTS/WTS.ino`.

## Instalação no Pi

```bash
git clone https://github.com/jitirana/radio-shams
```

```bash
cd radio-shams
```

```bash
sh install.sh
```

Depois edite `config.toml` (coordenadas, ganho, modo) e reinicie o Pi. Os serviços `radio-shams`
(observação) e `radio-shams-web` (página na porta 8080) sobem sozinhos.

Para atualizar:

```bash
git pull && sudo systemctl restart radio-shams
```

## Comandos úteis

Previsão para as próximas 7 noites, em horário local, a partir de agora (só o que dá para captar daqui:
Júpiter a 10° ou mais e o Sol abaixo; `*` marca as fontes ligadas a Io, as de maior chance):

```bash
python3 -m radioshams.predict -d 7
```

Só as fontes ligadas a Io, num mês:

```bash
python3 -m radioshams.predict -d 30 -i
```

Tabela passo a passo com CML III e fase de Io:

```bash
python3 -m radioshams.predict -t
```

Gerar o espectrograma de um CSV guardado (`keep_csv = true`):

```bash
python3 -m radioshams.spectrogram ~/radio-shams-data/20261207/20261207_0300.csv
```

Ver o serviço trabalhando:

```bash
journalctl -u radio-shams -f
```

## Configuração (`config.toml`)

| Chave | Padrão | O que faz |
|---|---|---|
| `observing.mode` | `jupiter` | `jupiter` (Júpiter acima e Sol abaixo do horizonte), `sun` (de dia) ou `always` |
| `receiver.gain_db` | 49,6 | máximo do RTL-SDR, necessário atrás do SpyVerter (com 30 o sinal de teste sumia); com antena grande, se aparecerem linhas "fantasmas" ou o fundo subir de repente, baixe para ~40 |
| `receiver.upconverter_hz` | 120000000 | offset do upconverter (SpyVerter 120 MHz, Ham It Up 125 MHz) |
| `receiver.device` | `""` | número de série do RTL-SDR (o `rtl_test` mostra). Vazio = o primeiro encontrado. Obrigatório com dois dongles no Pi (aqui: `"00000020"`; grave com `rtl_eeprom -d 0 -s 00000020`) |
| `prediction.min_altitude_deg` | 10 | Júpiter mais baixo que isso não entra na previsão |
| `prediction.days` | 7 | noites mostradas na página |
| `observing.keep_csv` | false | o CSV tem ~50 MB por bloco; por padrão fica só o PNG |

## O que esperar

- Júpiter: as tempestades Io-A/Io-B duram de minutos a 1-2 horas e aparecem como arcos ou manchas
  entre 18 e 24 MHz, perto dos horários marcados pela previsão. Precisam de antena boa e de um lugar silencioso.
- Sol: as explosões tipo III varrem a faixa de cima para baixo em poucos segundos; são bem mais fortes que
  Júpiter e um bom primeiro alvo (modo `sun`).
- A faixa de radiodifusão de 21,45-21,85 MHz aparece como linhas horizontais: é normal.

## Testes

```bash
python3 -m pytest -q
```

Não precisam do rádio.

Este projeto só recebe; nada aqui transmite.
