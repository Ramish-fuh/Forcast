# Data and Script 12

The original ZIP is split into two parts to fit GitHub's file size limit.
From this directory, reconstruct it with:

```sh
cat 'Data and Script 12.zip.part-aa' 'Data and Script 12.zip.part-ab' > 'Data and Script 12.zip'
shasum -a 256 'Data and Script 12.zip'
unzip -t 'Data and Script 12.zip'
```

Expected SHA-256:
`c495c117c652dac459f32a52d7963b807ec976e8a871ea21a5eb37359d611d30`
