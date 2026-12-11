#define _GNU_SOURCE
#include <unistd.h>
#include <sys/syscall.h>
/* Ask Linux to let this process use AMX tile registers, as Windows does by
   default. Wine itself never asks, so onnxruntime's AMX code would crash. */
__attribute__((constructor)) static void allow_amx(void) { syscall(SYS_arch_prctl, 0x1023, 18); }
