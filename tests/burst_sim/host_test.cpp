// Host test of burst_sim.ino: checks the signal profile and the DDS words.
#include <assert.h>
#include <stdio.h>
#include "Arduino.h"

static uint32_t fake_ms = 0;
static uint8_t shifted[5], n_shifted = 0;
static uint32_t dds_word = 0xFFFFFFFF;
static int pa = -1;
void digitalWrite(uint8_t pin, uint8_t v) {
  if (pin == 12) pa = v;
  if (pin == 9 && v == 1 && n_shifted == 5) {
    dds_word = shifted[0] | (shifted[1] << 8) | (shifted[2] << 16) | ((uint32_t)shifted[3] << 24);
    n_shifted = 0;
  }
}
void pinMode(uint8_t, uint8_t) {}
void shiftOut(uint8_t, uint8_t, uint8_t, uint8_t b) { if (n_shifted < 5) shifted[n_shifted++] = b; }
uint32_t millis() { return fake_ms; }
SerialT Serial;

#include "../../burst_sim/burst_sim.ino"

static double hzOf(uint32_t w) { return (double)w * REF_CLOCK_HZ / 4294967296.0; }

int main() {
  setup();
  assert(dds_word == 0 && pa == 0);
  printf("ok   boots silent, amplifier pin low\n");

  // every non-zero frequency stays inside 17-25 MHz
  for (int p = 0; p < 4; p++)
    for (uint32_t ms = 0; ms < PART_MS; ms += 10) {
      uint32_t f = partHz((Part)p, ms);
      assert(f == 0 || (f >= 17000000UL && f <= 25000000UL));
    }
  printf("ok   all signals inside 17-25 MHz\n");

  assert(partHz(PART_SUN, 0) == 25000000UL);
  assert(partHz(PART_SUN, PART_MS / 2) == 21000000UL);
  assert(partHz(PART_SUN, PART_MS - 1) > 17000000UL && partHz(PART_SUN, PART_MS - 1) < 17001000UL);
  printf("ok   Sun sweep 25 -> 17 MHz\n");

  // Jupiter: arc edge 24, middle 19 MHz; pulses on about 60-70 % of the time
  int on = 0;
  uint32_t lowest = 0xFFFFFFFF;
  for (uint32_t ms = 0; ms < PART_MS; ms += 10) {
    uint32_t f = partHz(PART_JUPITER, ms);
    if (f) { on++; if (f < lowest) lowest = f; }
  }
  assert(on > 3300 && on < 4500);
  assert(lowest >= 19000000UL && lowest < 19010000UL);
  printf("ok   Jupiter pulses along the 24-19-24 MHz arc\n");

  // cycle order and the DDS word for the marker
  uint32_t into;
  assert(partAt(MODE_CYCLE, 0, &into) == PART_MARKER);
  assert(partAt(MODE_CYCLE, 61000, &into) == PART_SUN && into == 1000);
  assert(partAt(MODE_CYCLE, 125000, &into) == PART_JUPITER);
  assert(partAt(MODE_CYCLE, 185000, &into) == PART_SILENCE);
  assert(partAt(MODE_CYCLE, 241000, &into) == PART_MARKER);
  fake_ms = 100;
  loop();
  assert(hzOf(dds_word) > 20999999.9 && hzOf(dds_word) < 21000000.1);
  fake_ms = 185000;
  loop();
  assert(dds_word == 0 && pa == 0);
  printf("ok   cycle marker -> Sun -> Jupiter -> silence, DDS words\n");
  printf("all tests passed\n");
  return 0;
}
