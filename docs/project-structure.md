# Project structure

A LUMA project can start with one entry file and add modules as it grows:

```text
my_project/
  main.luma
  math_tools.luma
  helpers/
    text.luma
```

Run it from any working directory with `luma run /path/to/my_project/main.luma`. Imports resolve relative to `main.luma`, not the shell's current directory. Nested dotted module names map to nested directories and a `.luma` file. Keep project modules within the project root.
