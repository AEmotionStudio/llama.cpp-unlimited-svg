# llama.cpp for Unlimited-SVG

Ready-made builds of [llama.cpp](https://github.com/ggml-org/llama.cpp)'s `llama-server` that can run
[Unlimited-SVG](https://huggingface.co/baidu/Unlimited-SVG), Baidu's model that redraws an image as editable SVG.
Standard llama.cpp cannot load it yet.

| Package | For |
| --- | --- |
| `llama-server-windows-x64-vulkan.zip` | Windows 10 and 11, with an NVIDIA, AMD or Intel graphics card |
| `llama-server-linux-x64-vulkan.tar.gz` | Linux (Ubuntu 22.04 or newer, or as recent), the same cards |
| `llama-server-macos-arm64-metal.tar.gz` | Macs with Apple Silicon, macOS 13.3 or newer |

They are under [Releases](https://github.com/AEmotionStudio/llama.cpp-unlimited-svg/releases), with checksums.
The model files are at [AEmotionStudio/Unlimited-SVG-GGUF](https://huggingface.co/AEmotionStudio/Unlimited-SVG-GGUF),
and that page has the command to run them.

## What is in them

llama.cpp at the commit in [LLAMA_COMMIT](LLAMA_COMMIT), plus [unlimited-svg.patch](unlimited-svg.patch). The patch is
[ggml-org/llama.cpp#33456](https://github.com/ggml-org/llama.cpp/pull/33456), unchanged: the model sees the image as
one 2048 × 2048 view, and the largest step of reading it is done in blocks so that it fits in memory. Nothing else is
changed. When that request is merged, this repository is no longer needed.

GitHub builds every package from [build.yml](.github/workflows/build.yml), then starts it and has it convert a
picture. GitHub's computers have no real graphics card, so that test uses the processor. With a graphics card, only
the Linux build has been tried, on an NVIDIA RTX 4070.

To build it yourself you need git, CMake, Ninja, a C++ compiler and, except on a Mac, the
[Vulkan SDK](https://vulkan.lunarg.com). Then:

```sh
./build.sh                    # the result is in out/
python3 test.py out models    # with the two model files in models/
```

## Credit

llama.cpp is by Georgi Gerganov and its contributors, under the [MIT licence](LICENSE). The patch is by
[NairoDorian](https://github.com/NairoDorian) and [automataIA](https://github.com/automataIA), starting from the one
[Xylolabs](https://huggingface.co/Xylolabs/Unlimited-SVG-GGUF) published. Packaged by Æmotion Studio.
