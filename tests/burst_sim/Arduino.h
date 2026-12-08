// Minimal Arduino stubs to compile burst_sim.ino on a PC.
#pragma once
#include <stdint.h>
#define OUTPUT 1
#define LOW 0
#define HIGH 1
#define LSBFIRST 0
#define F(s) (s)
void digitalWrite(uint8_t, uint8_t);
void pinMode(uint8_t, uint8_t);
void shiftOut(uint8_t, uint8_t, uint8_t, uint8_t);
uint32_t millis();
struct SerialT {
  void begin(long) {}
  int available() { return 0; }
  int read() { return -1; }
  template <class T> void print(T) {}
  template <class T> void println(T) {}
};
extern SerialT Serial;
