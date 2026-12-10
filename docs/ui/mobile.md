# Platform and mobile compatibility

LUMA UI's component tree and state model are platform-neutral, but the only graphical renderer in LUMA 0.8 is Tkinter/ttk.

| Platform | Status |
| --- | --- |
| Linux x86-64 | Tkinter 8.6 import verified in GitHub Actions; a graphical display session is required to launch windows. |
| Windows desktop | Tkinter is available in supported Python distributions, but LUMA's renderer has not been tested on Windows. |
| macOS desktop | Tkinter is available in supported Python distributions, but LUMA's renderer has not been tested on macOS. |
| Android | No renderer or APK/AAB packaging backend. |
| iOS | No renderer or app packaging backend. |

Resizable row/column layouts provide a useful foundation for different screen sizes, but there is no mobile renderer, touch-specific input system, responsive breakpoint engine or mobile packaging support yet.

A realistic Android path is a dedicated Android host (for example, Kotlin/Compose) that consumes a serialized UI descriptor/event protocol. An iOS path requires a SwiftUI/UIKit host, a Mac with Xcode, signing and provisioning. Neither host exists or has been tested. Xcode is not required for the current Python/Tk desktop renderer.
