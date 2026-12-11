; Каждый блок — отдельный пример.
; Входные данные находятся в xmm0 и xmm1, результат записывается в xmm0.

; 1. 2 × int64 + 2 × int64
PADDQ xmm0, xmm1

; 2. 4 × int32 + 4 × int32
PADDD xmm0, xmm1

; 3. 2 × double + 2 × double
ADDPD xmm0, xmm1

; 4. 4 × float32 + 4 × float32
ADDPS xmm0, xmm1

; Сложение 128-битных скаляров

; 5. int128 + int128 (x86-64 с SSE4.1)
MOVQ   rax, xmm0
MOVQ   rbx, xmm1
PEXTRQ rdx, xmm0, 1
PEXTRQ rcx, xmm1, 1
ADD    rax, rbx
ADC    rdx, rcx
MOVQ   xmm0, rax
PINSRQ xmm0, rdx, 1

; 6. float128 + float128 (libgcc, System V AMD64)
CALL __addtf3
