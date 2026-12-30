# SPDX-License-Identifier: Apache-2.0
import shutil
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py as _build_py


class build_py(_build_py):
    def run(self):
        super().run()
        src_lib = Path(__file__).resolve().parent / "lib"
        if src_lib.is_dir():
            dst_lib = Path(self.build_lib) / "pandora_qwen3_asr" / "lib"
            if dst_lib.exists():
                shutil.rmtree(dst_lib)
            shutil.copytree(src_lib, dst_lib)
            # Ensure PNPU DSP skel directory (lib/pnpu) is packaged.
            src_pnpu = Path(__file__).resolve().parent / "lib/pnpu"
            dst_pnpu = Path(self.build_lib) / "pandora_qwen3_asr" / "lib/pnpu"
            if src_pnpu.is_dir() and not dst_pnpu.is_dir():
                shutil.copytree(src_pnpu, dst_pnpu)


setup(cmdclass={"build_py": build_py})
