#!/usr/bin/env bash
# Fetch the pinned llama.cpp, apply the patch and build llama-server into out/. Extra arguments go to CMake.
set -euo pipefail
cd "$(dirname "$0")"
LLAMA_COMMIT="$(cat LLAMA_COMMIT)"

if [[ ! -d src/.git ]]; then
  git init -q src
  git -C src config core.autocrlf false
  git -C src remote add origin https://github.com/ggml-org/llama.cpp
fi
git -C src fetch -q --depth 1 origin "$LLAMA_COMMIT"
git -C src checkout -qf "$LLAMA_COMMIT"
git -C src clean -qfd
git -C src apply ../unlimited-svg.patch

OPTIONS=(-G Ninja -DCMAKE_BUILD_TYPE=Release
  -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_USE_PREBUILT_UI=OFF
  -DLLAMA_OPENSSL=OFF -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF)
case "$(uname -s)" in
  # Metal is built in. One program, nothing beside it.
  Darwin) OPTIONS+=(-DBUILD_SHARED_LIBS=OFF -DCMAKE_OSX_DEPLOYMENT_TARGET=13.3) ;;
  # Vulkan and the processor code are separate libraries, picked when the program starts: it then also
  # runs without a Vulkan driver, and on processors of any age.
  *) OPTIONS+=(-DBUILD_SHARED_LIBS=ON -DGGML_BACKEND_DL=ON -DGGML_CPU_ALL_VARIANTS=ON -DGGML_VULKAN=ON
       "-DCMAKE_INSTALL_RPATH=\$ORIGIN" -DCMAKE_BUILD_WITH_INSTALL_RPATH=ON) ;;
esac
cmake -S src -B build "${OPTIONS[@]}" "$@"
cmake --build build --target llama-server

rm -rf out
mkdir out
for file in build/bin/llama-server build/bin/llama-server.exe build/bin/*.so* build/bin/*.dll; do
  [[ -e "$file" ]] && cp -P "$file" out/
done
cp LICENSE out/LICENSE-llama.cpp
# The licences of the libraries llama.cpp includes.
find src/licenses src/vendor -iname 'LICENSE*' -type f | while read -r file; do
  name="$(basename "$(dirname "$file")")"
  [[ "$name" == licenses ]] && cp "$file" out/ || cp "$file" "out/LICENSE-$name"
done
ls -l out
