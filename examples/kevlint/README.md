# QNX 8.0.0 reference capture

Oke Habeeb Adedayo published the traceprinter export of a QNX 8.0.0 x86-64 QEMU workload in kevlint. The header identifies x86pc, two CPUs, 2,804,090,125 cycles/s and traceprinter 1.02. AgeScope includes the first 100 lines, with trailing whitespace trimmed and a final newline. There are no added application markers. The upstream author reports collecting the capture. AgeScope independently verified the bytes and decoded the excerpt on Linux. [Upstream capture and recording context](https://github.com/Adedayoke/kevlint/tree/edefe1a5383ddc743132c99b929db11ffdbc4ffd)

The original file has Git blob ID `f36bc82926098edc9d1b201b713bfcdeffa8139a`. The excerpt SHA-256 is `ffa1237d2e6e162c26977b58c03bc8cea7e1e2a274f8af141db0e7a96709eb55`. The upstream MIT license permits copying and redistribution with its copyright and permission notice. The included notice matches the pinned upstream license. [Included notice](COPYING) · [Upstream license](https://github.com/Adedayoke/kevlint/blob/edefe1a5383ddc743132c99b929db11ffdbc4ffd/LICENSE)

From the project root, reproduce the comparison and inspect two different CPU records.

```sh
url=https://raw.githubusercontent.com/Adedayoke/kevlint/edefe1a5383ddc743132c99b929db11ffdbc4ffd
mkdir -p build
curl -fsSL "$url/fixtures/demo_inversion.txt" -o build/upstream.txt
git hash-object build/upstream.txt
head -100 build/upstream.txt | sed 's/[[:space:]]*$//' | cmp - examples/kevlint/target-excerpt.txt
sha256sum examples/kevlint/target-excerpt.txt
python3 -m host.inspect_qnx examples/kevlint/target-excerpt.txt
sed -n '24p;29p' examples/kevlint/target-excerpt.txt
```

Line 24 identifies PID 2412568, TID 1 running on CPU 0. Line 29 identifies PID 1, TID 4 running on CPU 1. The excerpt supports a thread inventory. Sample-age computation requires additional application markers.
