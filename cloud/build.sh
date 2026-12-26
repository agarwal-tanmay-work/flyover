#!/bin/sh
# The photo reader (GDAL, inside rasterio) needs the XML library expat. The machine that runs the function
# does not have it, the machine that builds it does. So take it along.
set -e
mkdir -p lib
found=$(ls /usr/lib64/libexpat.so.1 /lib64/libexpat.so.1 /usr/lib/x86_64-linux-gnu/libexpat.so.1 2>/dev/null | head -1)
cp -L "$found" lib/libexpat.so.1
ls -la lib
