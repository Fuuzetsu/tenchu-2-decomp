{
  description = "Tenchu 2 (Japan) matching decompilation";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs";
    flake-utils.url = "github:numtide/flake-utils";
    splat.url = "github:Fuuzetsu/splat-overlay";
    spimdisasm.url = "github:Fuuzetsu/spimdisasm-overlay";
    m2c.url = "github:Fuuzetsu/m2c-overlay";
    m2c-src.follows = "m2c/m2c";
    pyproject-nix.follows = "m2c/pyproject-nix";
    maspsx = {
      url = "github:mkst/maspsx";
      flake = false;
    };
    nixpkgs-tools.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs = inputs: inputs.flake-utils.lib.eachDefaultSystem (system:
    let
      pkgs = import inputs.nixpkgs {
        inherit system;
        overlays = [ inputs.splat.overlays.default inputs.spimdisasm.overlays.default ];
      };
      tooling = import inputs.nixpkgs-tools { inherit system; };
      python = tooling.python3.withPackages (p: [ p.pyyaml p.unicorn p.capstone ]);
      cc1 = pkgs.runCommandLocal "cc1-281" {
        src = pkgs.fetchurl {
          url = "https://github.com/decompals/old-gcc/releases/download/0.17/gcc-2.8.1-psx.tar.gz";
          sha256 = "f6f6e883942d4d3289d048236c672e71ed410e546aaae8ff655952f1567e1be0";
        };
        dontFixup = true;
      } ''
        mkdir -p "$out/bin"
        tar xzf "$src" cc1
        install -m755 cc1 "$out/bin/cc1-281"
      '';
      # Complete PsyQ GEO_00/GEO_01 objects use the older compiler. Game code
      # remains on 2.8.1; config/compiler_profiles.json records the attribution.
      cc1-272 = pkgs.runCommandLocal "cc1-272" {
        src = pkgs.fetchurl {
          url = "https://github.com/decompals/old-gcc/releases/download/0.17/gcc-2.7.2-psx.tar.gz";
          sha256 = "500a459b3485e885a8d302cac23c2a4632f3900e03a09153f6190699fd723571";
        };
        dontFixup = true;
      } ''
        mkdir -p "$out/bin"
        tar xzf "$src" cc1
        install -m755 cc1 "$out/bin/cc1-272"
      '';
      maspsxSrc = pkgs.applyPatches {
        name = "maspsx-patched";
        src = inputs.maspsx;
        patches = [ ./nix/maspsx-gp-extern.patch ./nix/maspsx-stabs.patch ];
      };
      maspsx = pkgs.writeShellScriptBin "maspsx" ''
        exec ${pkgs.python3}/bin/python3 ${maspsxSrc}/maspsx.py "$@"
      '';
      m2cSrc = pkgs.applyPatches {
        name = "m2c-patched";
        src = inputs.m2c-src;
        patches = pkgs.lib.filesystem.listFilesRecursive ./nix/m2c;
      };
      m2cProject = inputs.pyproject-nix.lib.project.loadPyproject { projectRoot = m2cSrc; };
      m2cPython = pkgs.python3.withPackages
        (m2cProject.renderers.withPackages { python = pkgs.python3; });
      m2c = pkgs.writeShellScriptBin "m2c.py" ''
        exec ${m2cPython}/bin/python ${m2cSrc}/m2c.py "$@"
      '';
      cpp = pkgs.writeShellScriptBin "cpp" ''
        exec ${pkgs.gcc}/bin/cpp "$@"
      '';
    in {
      devShells.default = pkgs.pkgsCross.mipsel-linux-gnu.mkShell {
        nativeBuildInputs = [
          cc1 cc1-272 maspsx m2c cpp python pkgs.splat pkgs.spimdisasm
          pkgs.ripgrep pkgs.git tooling.ruff tooling.gitleaks tooling.actionlint
        ];
        LANG = "C.UTF-8";
        shellHook = ''
          unset out outputs name builder stdenv system shell phases patches shellHook
        '';
      };
    });
}
