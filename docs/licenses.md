# Community licensing

Manbo Community source in `community/` is distributed under [GNU GPL version 3 only](../LICENSE). The separate Standard installers are not licensed by this repository. Use the Manbo name and cat mark to identify the original project; do not present unofficial builds as official releases.

The source checkout does not vendor third-party libraries or OCR weights. Installing the requirements downloads external packages. Before redistributing a bundled application, review the licenses, copyright notices and source obligations for the exact versions and bundled native libraries.

- [Qt for Python](https://doc.qt.io/qtforpython-6/licenses.html) provides the UI. Check the licenses for Qt, PySide6 and Shiboken in your distribution.
- [RapidOCR](https://github.com/RapidAI/RapidOCR) and [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) provide the recognition pipeline and model family. Model files come from the installed OCR package.
- [ONNX Runtime](https://github.com/microsoft/onnxruntime), [NumPy](https://numpy.org/) and [OpenCV](https://opencv.org/) handle inference and images.
- [Requests](https://requests.readthedocs.io/) handles HTTPS. External translation services selected or configured by the user have their own terms, quotas and availability.
- [PyInstaller](https://pyinstaller.org/) is an optional build tool.
