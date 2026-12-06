# Changelog

<!--next-version-placeholder-->

## v0.15.0 (2026-12-06)

### Chores

- Clean up improvements.md, it is already in the history of the repository
  ([`8b91d8b`](https://github.com/blendernc/blendernc/commit/8b91d8b7b78550e83049abfdfd5fb73016098be3))

- Rename functions to follow snake_case convention and remove repeated code
  ([`f76a90e`](https://github.com/blendernc/blendernc/commit/f76a90ec5d039f93331fda7b613cc9527d3c92bd))

### Continuous Integration

- Switch to commitlint.config.mjs to ignore pre-commit.ci commits, and include core tests in the
  actions
  ([`d3aade1`](https://github.com/blendernc/blendernc/commit/d3aade1c3050aa4d00b58fdffe2b1e06f0bb9edc))

### Features

- Add translations to multiple languages
  ([`cbe2fcc`](https://github.com/blendernc/blendernc/commit/cbe2fccb7b4d14c756423a587ea7099277b85d1c))

### Testing

- Stop checking the translation template against the code
  ([`ce1d4fe`](https://github.com/blendernc/blendernc/commit/ce1d4fe3d47236485accece0c2c2f5decaa0b002))


## v0.14.0 (2026-12-06)

### Features

- Fakeuser for nodetree used
  ([`72ce728`](https://github.com/blendernc/blendernc/commit/72ce728efbcd9fd1e419030bed0bbe773cff616d))

### Performance Improvements

- Halve volume frame memory, read variables once and stop the update cascade
  ([`4b3012c`](https://github.com/blendernc/blendernc/commit/4b3012ca8d5d1a145b25b1c6eab444f822f60c28))

- Improve KD-tree with multiple cores, avoid loading multiple times the data, and fix found issue
  with disconnect_links
  ([`39f32fa`](https://github.com/blendernc/blendernc/commit/39f32fa398a56b24cab1fb3941e3422163403ca5))


## v0.13.0 (2026-12-03)

### Continuous Integration

- Add tests for Blender 5.3
  ([`27af13e`](https://github.com/blendernc/blendernc/commit/27af13edf2e7cb7601f84df9f23713ce41a262fd))

- **pre-commit.ci**: Pre-commit autoupdate
  ([`97bb529`](https://github.com/blendernc/blendernc/commit/97bb5297be579e73ac014ea4523f3d874ec65076))

### Documentation

- Add WIP labels
  ([`0f42c05`](https://github.com/blendernc/blendernc/commit/0f42c05f55bf71a1f8c4b0b2108f4b640e009553))

- Document examples using node trees for 2D and 3D datacubes
  ([`24f9162`](https://github.com/blendernc/blendernc/commit/24f9162913d31a63dee5ea89c987568c22f8dd62))

- Start of volume tutorial
  ([`3e1433f`](https://github.com/blendernc/blendernc/commit/3e1433f05eb9b15d96974d99f0fb0377b1bfd9cb))


## v0.12.0 (2026-11-27)

### Bug Fixes

- Background voxel value is zero instead of variable min value
  ([`36071c1`](https://github.com/blendernc/blendernc/commit/36071c1c31f9d7609515108efce83754babe9fd8))

- Grid has now variable_mask attribute
  ([`3edd6e4`](https://github.com/blendernc/blendernc/commit/3edd6e46b3bf766ec80c1a5ed13ef64f1e0bdbc2))

- Order the variable mask following C code
  ([`c474bbe`](https://github.com/blendernc/blendernc/commit/c474bbeefbf4d6912ee5b02c4d327276f9e66346))

### Chores

- Add plataforms in manifest
  ([`d435672`](https://github.com/blendernc/blendernc/commit/d435672df019dad30f659f07194b261680347508))

- Update poetry.lock to fix build issue
  ([`11c8165`](https://github.com/blendernc/blendernc/commit/11c81653acc2f447749d4d7d1db8c51af6891808))

### Continuous Integration

- Export poetry plugin for poetry > 2
  ([`db25f88`](https://github.com/blendernc/blendernc/commit/db25f8898bdbee21d9f0338839983906b1baf436))

- Force install of plugin export
  ([`fcd43df`](https://github.com/blendernc/blendernc/commit/fcd43df72863e07b702447e565aad733e02cb2af))

- Install poetry to build extension
  ([`c980a60`](https://github.com/blendernc/blendernc/commit/c980a6001c80a40010aa93737b8a52016844bac1))

### Features

- Add mask to voxels for nan values
  ([`a2949f8`](https://github.com/blendernc/blendernc/commit/a2949f8572f2c55828c20cb916e58651fca19c42))

- Volume interpolates vertical coordinates instead of fixing them to a constant thickness
  ([`57bae7f`](https://github.com/blendernc/blendernc/commit/57bae7f6405448f83b92b66fe2273d6a37f361c7))


## v0.11.0 (2026-11-25)

### Chores

- Fix vulnerability with pillow
  ([`37ce905`](https://github.com/blendernc/blendernc/commit/37ce9052cdfd56f3b3751e117030681053978ff3))

- Update and remove dead code and clean up
  ([`07a8aa3`](https://github.com/blendernc/blendernc/commit/07a8aa33b6742cc999059ff48c261e1f1dd1e67a))

### Continuous Integration

- **pre-commit.ci**: Pre-commit autoupdate
  ([`d48870a`](https://github.com/blendernc/blendernc/commit/d48870acf35ef765466a847c6ef776119c10c63b))

### Features

- Datacube Slice accepts datacubes and variables, fix grid slicing
  ([`130d64c`](https://github.com/blendernc/blendernc/commit/130d64c55fa7e3e594dcf417142c7deffc06e6c4))

### Refactoring

- Move UI logic to ui.py, make nodes and datacube simpler, as well as remove duplicated strings and
  functions
  ([`865c5dd`](https://github.com/blendernc/blendernc/commit/865c5ddb8bce2363d2fb0ced142414a9e735fcef))


## v0.10.1 (2026-11-17)

### Bug Fixes

- Variable displays all variables in dataset, variable and coords update if datacube changes,
  animation now applies materials
  ([`d28af37`](https://github.com/blendernc/blendernc/commit/d28af3705096d0d80b4e1a05e159dd8895ab049a))

- Volume node keeps user transformation
  ([`606abfd`](https://github.com/blendernc/blendernc/commit/606abfd77e5fe3b91f6b1dae319a2c209314ad82))

### Chores

- Change cmapsNode to ShaderNodeValToCMAP and fix test
  ([`f3f8032`](https://github.com/blendernc/blendernc/commit/f3f8032c243182b0965afa385705aceeea7c351d))

### Continuous Integration

- **pre-commit.ci**: Pre-commit autoupdate
  ([`3a97893`](https://github.com/blendernc/blendernc/commit/3a97893dfe738d6a024c61aae4b1b4d05a2663c1))


## v0.10.0 (2026-11-16)

### Documentation

- Include 4D visualization in README.md
  ([`5dff8cb`](https://github.com/blendernc/blendernc/commit/5dff8cbc34e4538e3177f2ec6b3468e659f7d81c))

- Make reference only to blender 5.2+ and release updates the installation links
  ([`e16325a`](https://github.com/blendernc/blendernc/commit/e16325a453c827c95b43b29b4ced593c62a048dd))


## v0.9.3 (2026-11-16)

### Bug Fixes

- Support nodetrees not named BLENDERNC and debug node accepting all links
  ([`341a560`](https://github.com/blendernc/blendernc/commit/341a560ec9c37e3bb14f02d5f2946f063cc8e051))

### Chores

- Update README.md
  ([`53ab8ca`](https://github.com/blendernc/blendernc/commit/53ab8cafe2449911b962fadc71dbd99edf06c13c))


## v0.9.2 (2026-11-15)

### Bug Fixes

- Bump up and change semantic release
  ([`5d9b511`](https://github.com/blendernc/blendernc/commit/5d9b511ceaaaf4834a7a646b8d595477f94358c2))


## v0.9.1 (2026-11-15)

### Fix

* Remove text from README.md ([`96196e3`](https://github.com/blendernc/blendernc/commit/96196e35c8f466b01fcf3fc91b4e958f7dee98b4))

## v0.9.0 (2026-11-15)

### Feature

* Change the configuration of readthedocs ([`259118e`](https://github.com/blendernc/blendernc/commit/259118e84c683552996f9d4a2be4a41f5c09cbb6))
* Change the badge in docs ([`b95abe0`](https://github.com/blendernc/blendernc/commit/b95abe06018f7cb604faae2bfa2fb3a1b0c59c70))

### Documentation

* Change config path in readthedocs.yml ([`2c137d2`](https://github.com/blendernc/blendernc/commit/2c137d201538ab3e4e733a385bb225291f7e9023))
* Change path in readthedocs.yml ([`69c8b9d`](https://github.com/blendernc/blendernc/commit/69c8b9ddf7f7852ff05f87793a2fcd72b41f642e))
* Configure readthedocs.yml ([`23188bb`](https://github.com/blendernc/blendernc/commit/23188bbb20a150b508e16692fc17da55e1e032c0))
* Change config path in readthedocs.yml ([`0a13059`](https://github.com/blendernc/blendernc/commit/0a130590bf89301282a781ffa7f6181522b01ce8))
* Change path in readthedocs.yml ([`924785f`](https://github.com/blendernc/blendernc/commit/924785f380c5cf000cfa7c8165176cc22d9839a3))
* Configure readthedocs.yml ([`3197290`](https://github.com/blendernc/blendernc/commit/3197290ee39f698bb38b33b03acb9edea71bcd9b))
* Update .readthedocs.yaml ([`b670d68`](https://github.com/blendernc/blendernc/commit/b670d68ac08ad093a25499e22660044477379bd3))
* Change installation info to point to release page ([`4b55ad6`](https://github.com/blendernc/blendernc/commit/4b55ad6a5c8889bcdde3b614e2f688bf2d6c4995))

## v0.8.0 (2026-11-15)

### Feature

* Build zips for different OS with the release ([`5e08a7f`](https://github.com/blendernc/blendernc/commit/5e08a7fc84193389ffa7b549453fc608e82a893e))
