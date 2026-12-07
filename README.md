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

O desenho é gerado por `python3 tools/dipole.py docs/dipole-20m.svg`.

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
| `receiver.gain_db` | 30 | abaixe se as emissoras de 21,45-21,85 MHz saturarem |
| `receiver.upconverter_hz` | 120000000 | offset do upconverter (SpyVerter 120 MHz, Ham It Up 125 MHz) |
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
