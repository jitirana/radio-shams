// burst_sim - test signal generator for radio-shams
//
// Arduino Nano + AD9850 (the same board and wiring as the WTS beacon) makes
// signals that look like what radio-shams is waiting for, so the whole chain
// SpyVerter -> RTL-SDR -> Pi -> spectrogram -> web page can be tested without
// the sky.
//
// THIS IS NOT A TRANSMITTER. 17-25 MHz is not an amateur band for this licence:
// the output goes ONLY by cable, through the ~70 dB resistive attenuator in the
// README, into the SpyVerter input. Never connect an antenna.
//
// Program (repeats every 4 min, or pick one part from the serial monitor):
//   0-60 s    marker: steady carrier at 21.000 MHz (frequency check)
//   60-120 s  "Sun": slow sweep 25 -> 17 MHz, like a type III burst slowed down
//             so that it shows in the 1 s rows of rtl_power
//   120-180 s "Jupiter": short pulses along an arc 24 -> 19 -> 24 MHz
//   180-240 s silence (0 Hz), to compare with the background
//
// Serial monitor at 9600 baud, one letter + Enter:
//   c = full cycle (default)   m = marker only   s = Sun only
//   j = Jupiter only           o = off
//
// To go back to the WSPR beacon, upload WTS/WTS.ino again.

#include <stdint.h>

// ---- settings --------------------------------------------------------------
#define REF_CLOCK_HZ   124999300UL   // same calibration as the WTS beacon
#define MARKER_HZ      21000000UL
#define SWEEP_TOP_HZ   25000000UL
#define SWEEP_BOTTOM_HZ 17000000UL
#define ARC_EDGE_HZ    24000000UL    // Jupiter arc: starts and ends here...
#define ARC_MIDDLE_HZ  19000000UL    // ...and dips to here in the middle
#define PART_MS        60000UL
#define UPDATE_MS      50UL          // frequency update period

// ---- pins (as in WTS) --------------------------------------------------------
#define DDS_W_CLK      8
#define DDS_FQ_UD      9
#define DDS_DATA       10
#define DDS_RESET      11
#define PA_ENABLE_PIN  12            // the WTS amplifier stays OFF here

enum Mode { MODE_CYCLE, MODE_MARKER, MODE_SUN, MODE_JUPITER, MODE_OFF };
enum Part { PART_MARKER, PART_SUN, PART_JUPITER, PART_SILENCE };

// ---- signal profile (pure functions, tested on the PC) ----------------------

// Small deterministic pseudo-random generator for the Jupiter pulses.
static uint32_t lcg(uint32_t x) { return x * 1664525UL + 1013904223UL; }

// Is a Jupiter pulse on at `ms` into the part? Pulses of 0.5-2 s with gaps of
// 0.3-1 s (like L bursts), the same pattern every time. rtl_power listens to
// each part of the band only a fraction of every second, so short pulses get lost.
bool jupiterPulseOn(uint32_t ms) {
  uint32_t seed = 12345, t = 0;
  bool on = true;
  while (true) {
    seed = lcg(seed);
    uint32_t len = on ? 500 + (seed >> 16) % 1500 : 300 + (seed >> 16) % 700;
    if (ms < t + len) return on;
    t += len;
    on = !on;
  }
}

// Frequency for a part at `ms` into it; 0 = no signal.
uint32_t partHz(Part part, uint32_t ms) {
  if (ms >= PART_MS) ms = PART_MS - 1;
  switch (part) {
    case PART_MARKER:
      return MARKER_HZ;
    case PART_SUN:
      return SWEEP_TOP_HZ - (uint32_t)((uint64_t)(SWEEP_TOP_HZ - SWEEP_BOTTOM_HZ) * ms / PART_MS);
    case PART_JUPITER: {
      if (!jupiterPulseOn(ms)) return 0;
      // parabola: edge at 0 and PART_MS, middle at PART_MS/2
      int64_t x = (int64_t)ms * 2 - (int64_t)PART_MS;                // -PART..+PART
      uint64_t depth = (uint64_t)(ARC_EDGE_HZ - ARC_MIDDLE_HZ);
      uint64_t rise = depth * (uint64_t)(x * x) / ((uint64_t)PART_MS * PART_MS);
      return ARC_MIDDLE_HZ + (uint32_t)rise;
    }
    default:
      return 0;
  }
}

// Which part and how far into it, for a mode at `ms` since the mode started.
Part partAt(Mode mode, uint32_t ms, uint32_t *intoPart) {
  *intoPart = ms % PART_MS;
  switch (mode) {
    case MODE_MARKER:  return PART_MARKER;
    case MODE_SUN:     return PART_SUN;
    case MODE_JUPITER: return PART_JUPITER;
    case MODE_OFF:     return PART_SILENCE;
    default:           return (Part)((ms / PART_MS) % 4);
  }
}

uint32_t tuningWord(uint32_t hz) {
  return (uint32_t)((((uint64_t)hz << 32) + REF_CLOCK_HZ / 2) / REF_CLOCK_HZ);
}

// ---- AD9850 ----------------------------------------------------------------
void pulseClock(uint8_t pin) {
  digitalWrite(pin, HIGH);
  digitalWrite(pin, LOW);
}

void setDDSWord(uint32_t w) {
  for (uint8_t i = 0; i < 4; i++) shiftOut(DDS_DATA, DDS_W_CLK, LSBFIRST, (w >> (8 * i)) & 0xFF);
  shiftOut(DDS_DATA, DDS_W_CLK, LSBFIRST, 0x00);
  pulseClock(DDS_FQ_UD);
}

// ---- main ------------------------------------------------------------------
Mode mode = MODE_CYCLE;
uint32_t modeStartMs = 0, lastUpdateMs = 0;
int lastPart = -1;
uint32_t lastWord = 0xFFFFFFFF;

const char *partName(Part p) {
  switch (p) {
    case PART_MARKER:  return "marcador 21,000 MHz";
    case PART_SUN:     return "Sol: varredura 25 -> 17 MHz";
    case PART_JUPITER: return "Jupiter: pulsos 24 -> 19 -> 24 MHz";
    default:           return "silencio (0 Hz)";
  }
}

void setMode(Mode m) {
  mode = m;
  modeStartMs = millis();
  lastPart = -1;
}

void setup() {
  pinMode(DDS_W_CLK, OUTPUT);
  pinMode(DDS_FQ_UD, OUTPUT);
  pinMode(DDS_DATA, OUTPUT);
  pinMode(DDS_RESET, OUTPUT);
  pinMode(PA_ENABLE_PIN, OUTPUT);
  digitalWrite(PA_ENABLE_PIN, LOW);
  pulseClock(DDS_RESET);
  pulseClock(DDS_W_CLK);
  pulseClock(DDS_FQ_UD);
  setDDSWord(0);

  Serial.begin(9600);
  Serial.println(F("burst_sim - gerador de teste do radio-shams"));
  Serial.println(F("SO POR CABO com atenuador ate o SpyVerter. Nunca ligue antena."));
  Serial.println(F("c=ciclo m=marcador s=Sol j=Jupiter o=desliga"));
  setMode(MODE_CYCLE);
}

void loop() {
  if (Serial.available()) {
    char ch = Serial.read();
    if (ch == 'c') setMode(MODE_CYCLE);
    if (ch == 'm') setMode(MODE_MARKER);
    if (ch == 's') setMode(MODE_SUN);
    if (ch == 'j') setMode(MODE_JUPITER);
    if (ch == 'o') setMode(MODE_OFF);
  }

  uint32_t now = millis();
  if (now - lastUpdateMs < UPDATE_MS) return;
  lastUpdateMs = now;

  uint32_t into;
  Part part = partAt(mode, now - modeStartMs, &into);
  if ((int)part != lastPart) {
    lastPart = part;
    Serial.print(now / 1000);
    Serial.print(F(" s: "));
    Serial.println(partName(part));
  }
  uint32_t w = tuningWord(partHz(part, into));
  if (w != lastWord) {
    setDDSWord(w);
    lastWord = w;
  }
}
