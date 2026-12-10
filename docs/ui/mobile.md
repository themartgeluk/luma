# Mobile compatibility

LUMA UI's component tree and state model are platform-neutral, and its layout uses resizable rows/columns. This is a foundation for a future mobile renderer, not mobile platform support.

There is no Android APK/AAB backend and no iOS build backend in LUMA 0.8. The Tk renderer is a desktop renderer and does not run as an Android/iOS application. A future Android path could use a dedicated Android host (for example, a Kotlin/Compose bridge) that consumes a serialized UI descriptor/event protocol. An iOS path requires a SwiftUI/UIKit host and macOS with Xcode, signing and provisioning. Neither host exists or has been tested yet.
