# text_utils

A small example LUMA library package demonstrating exports, package metadata and reusable functions.

## Usage

Add the package to your project's dependencies:

~~~toml
[dependencies]
text_utils = "^1.0.0"
~~~

Then import it in a LUMA module:

~~~luma
import text_utils
say text_utils.label("packages")
~~~

Publish from this directory with lpm publish after configuring a registry and publisher token.
