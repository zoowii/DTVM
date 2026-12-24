;; WebAssembly 2.0/3.0 sign-extension + typed-select + extended-const workload
;; Clean-room workload exercising i32.extend8_s, i32.extend16_s, i64.extend32_s,
;; typed select (0x1c) across i32/i64/f32/f64, and extended-const global/data offsets.
(module
  (memory (export "memory") 1)
  (global $g_seed_i32 i32
    (i32.add (i32.mul (i32.const 2147418113) (i32.const 3))
             (i32.sub (i32.const 0) (i32.const 19))))
  (global $g_seed_i64 i64
    (i64.mul (i64.add (i64.const 4294967297) (i64.const 42))
             (i64.const 2654435761)))
  (global $g_data_off i32
    (i32.add (i32.const 256) (i32.mul (i32.const 16) (i32.const 4))))
  (data (i32.add (i32.const 256) (i32.mul (i32.const 16) (i32.const 4)))
    "\89\be\f3\28\5d\92\c7\fc\31\66\9b\d0\05\3a\6f\a4\d9\0e\43\78\ad\e2\17\4c\81\b6\eb\20\55\8a\bf\f4\29\5e\93\c8\fd\32\67\9c\d1\06\3b\70\a5\da\0f\44\79\ae\e3\18\4d\82\b7\ec\21\56\8b\c0\f5\2a\5f\94")

  (func (export "run") (param $iters i32) (result i64)
    (local $it i32) (local $idx i32) (local $raw i32) (local $e8 i32) (local $e16 i32)
    (local $sel_i32 i32) (local $e32_64 i64) (local $alt_i64 i64) (local $sel_i64 i64)
    (local $f32_a f32) (local $f32_b f32) (local $sel_f32_bits i32)
    (local $f64_a f64) (local $f64_b f64) (local $sel_f64_bits i64)
    (local $acc i64) (local $it_mask i32) (local $it_31 i32)

    (local.set $acc
      (i64.xor
        (i64.xor (i64.const -3750763034362895579) (global.get $g_seed_i64))
        (i64.extend_i32_u (global.get $g_seed_i32))))

    (if (i32.gt_s (local.get $iters) (i32.const 0))
      (then
        (local.set $it (i32.const 0))
        (loop $iter
          (local.set $it_mask (i32.mul (local.get $it) (i32.const 16843009)))
          (local.set $it_31 (i32.mul (local.get $it) (i32.const 31)))
          (local.set $idx (i32.const 0))
          (loop $lane
            (local.set $raw
              (i32.xor
                (i32.load (i32.add (global.get $g_data_off) (i32.shl (local.get $idx) (i32.const 2))))
                (local.get $it_mask)))
            (local.set $e8 (i32.extend8_s (i32.xor (local.get $raw) (local.get $idx))))
            (local.set $e16 (i32.extend16_s (i32.xor (i32.shr_u (local.get $raw) (i32.const 8)) (local.get $it_31))))
            (local.set $sel_i32
              (select (result i32)
                (local.get $e8)
                (local.get $e16)
                (i32.and (i32.add (local.get $e8) (local.get $idx)) (i32.const 1))))
            (local.set $e32_64
              (i64.extend32_s
                (i64.extend_i32_u (i32.xor (local.get $sel_i32) (global.get $g_seed_i32)))))
            (local.set $alt_i64
              (i64.xor
                (i64.rotl (local.get $e32_64) (i64.const 13))
                (global.get $g_seed_i64)))
            (local.set $sel_i64
              (select (result i64)
                (local.get $e32_64)
                (local.get $alt_i64)
                (i32.eqz (i32.and (i32.add (local.get $idx) (local.get $it)) (i32.const 2)))))
            (local.set $f32_a
              (f32.reinterpret_i32
                (select (result i32)
                  (i32.xor (local.get $sel_i32) (i32.const -2147483648))
                  (i32.or (i32.const 2143289344) (i32.and (local.get $idx) (i32.const 255)))
                  (i32.and (local.get $idx) (i32.const 1)))))
            (local.set $f32_b
              (f32.reinterpret_i32 (i32.xor (local.get $e16) (i32.const 1065353216))))
            (local.set $sel_f32_bits
              (i32.reinterpret_f32
                (select (result f32)
                  (local.get $f32_a)
                  (local.get $f32_b)
                  (i32.and (local.get $e8) (i32.const 128)))))
            (local.set $f64_a
              (f64.reinterpret_i64
                (i64.xor (local.get $sel_i64) (i64.const -9223372036854775808))))
            (local.set $f64_b
              (f64.reinterpret_i64
                (i64.or
                  (i64.const -2251799813685248)
                  (i64.extend_i32_u
                    (i32.add
                      (i32.mul (local.get $idx) (i32.const 257))
                      (i32.and (local.get $it) (i32.const 255)))))))
            (local.set $sel_f64_bits
              (i64.reinterpret_f64
                (select (result f64)
                  (local.get $f64_a)
                  (local.get $f64_b)
                  (i32.and (local.get $sel_f32_bits) (i32.const 1)))))
            (local.set $acc
              (i64.mul
                (i64.xor
                  (i64.xor (i64.xor (local.get $acc) (local.get $sel_i64)) (local.get $sel_f64_bits))
                  (i64.extend_i32_u (local.get $sel_f32_bits)))
                (i64.const 1099511628211)))
            (local.set $idx (i32.add (local.get $idx) (i32.const 1)))
            (br_if $lane (i32.lt_u (local.get $idx) (i32.const 16))))
          (local.set $it (i32.add (local.get $it) (i32.const 1)))
          (br_if $iter (i32.lt_s (local.get $it) (local.get $iters))))))
    (local.get $acc))
)
