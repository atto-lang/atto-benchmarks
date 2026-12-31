//! Copy into src/ beside the four modules of atto-source.cranelift #1162
//! at 2302803402221626693f551ab5032b720864370e. Build with
//! rustc --edition 2024 -O src/cranelift.rs -o placement-bench
//! One warmup and five batches of 1024 trusted actors per placement.
//! Includes host spawn, slab allocation, first scoped write and ID collection.
//! Excludes domain creation, verification, retirement and guest dispatch.
//! Hosted is bookkeeping only. No sandbox provisioning or security claim.
pub mod actor_placement;
pub mod actor_slab_heap;
pub mod actor_slab_temporal_heap;
pub mod receive_admission_v1;
use actor_placement::*;
use actor_slab_heap::Config;
use std::time::Instant;
const CAP: usize = 1 << 20;
fn main() {
    for label in ["shared", "isolated", "hosted"] {
        let mut samples = vec![];
        for _ in 0..6 {
            let mut b = Broker::new(CAP * 1024);
            let p = match label {
                "shared" => Placement::Direct(Dispatch::Shared),
                "isolated" => Placement::Direct(Dispatch::Isolated),
                _ => Placement::Hosted(b.tenant(CAP * 1024).unwrap()),
            };
            let mut ids = Vec::with_capacity(1024);
            let now = Instant::now();
            for i in 0..1024 {
                let mut c = Config::new(65536, 65536);
                c.commit_granule = 4096;
                c.handle_capacity = 2;
                c.handle_generation_bits = 2;
                let a = b.spawn(Trust::Trusted, p, c, 2, 2, CAP).unwrap();
                let h = b.allocate(a, 8).unwrap();
                b.with_loan(a, &h, actor_slab_temporal_heap::Mode::Write, |mut v| {
                    v.write(0, i as u8)
                })
                .unwrap()
                .unwrap();
                ids.push((a, h));
            }
            let elapsed = now.elapsed().as_nanos() / 1024;
            for (i, (a, h)) in ids.into_iter().enumerate() {
                assert_eq!(
                    b.with_loan(a, &h, actor_slab_temporal_heap::Mode::Read, |v| v.read(0))
                        .unwrap()
                        .unwrap(),
                    i as u8
                );
                b.retire(a).unwrap();
            }
            samples.push(elapsed);
        }
        samples.remove(0);
        samples.sort();
        println!("{label} {samples:?} ns/actor");
    }
}
