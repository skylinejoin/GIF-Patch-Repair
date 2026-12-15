# Release licensing notes

The historical project did not have a standalone license in either audit. This package contains a new implementation of general-purpose mask-based repair inspired by that experiment, plus synthetic fixtures and tests. No original input media, third-party application source trees or dependency binaries are included.

- The repository owner selected MIT for the current release; see [LICENSE](LICENSE). This does not change the licensing of the historical project or grant rights in third-party materials.
- Runtime dependencies are installed separately: OpenCV, Pillow and NumPy have their own license terms. Their license grants and attribution requirements are not replaced by this project's license.
- Use only authorized media. Generated examples in `examples/generate_demo.py` do not require the original private image or cartoon.
