{
  description =
    "factcheck: checks the claims a project's documentation makes against the repository it documents";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";

  outputs =
    { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];
      forAll = f: nixpkgs.lib.genAttrs systems
        (system: f nixpkgs.legacyPackages.${system});
      pkg = pkgs: pkgs.stdenv.mkDerivation {
        name = "factcheck";
        src = self;
        nativeBuildInputs = [ pkgs.makeWrapper ];
        dontBuild = true;
        installPhase = ''
          mkdir -p $out/share/factcheck
          # The whole tree, not a list: the suite exercises the repo's own
          # agent hooks, scripts, plugins and wiki, so a trimmed copy cannot
          # run bin/factcheck-test (11 of 48 test files failed on one).
          cp -r . $out/share/factcheck/
          makeWrapper $out/share/factcheck/bin/factcheck $out/bin/factcheck \
            --prefix PATH : ${pkgs.python3}/bin
          makeWrapper $out/share/factcheck/bin/factcheck-test $out/bin/factcheck-test \
            --prefix PATH : ${pkgs.python3}/bin
        '';
      };
    in
    {
      packages = forAll (pkgs: { default = pkg pkgs; });

      # `nix develop`: what scripts/check and the agent hooks need.
      # python3 is 3.11, the supported floor (AGENTS.md, Conventions), so
      # a stdlib API newer than 3.11 fails here and not only in CI's 3.11
      # job. gh is what the issue-refs check and skill ship call; jq is
      # the usual parser for the JSON payload Claude Code hands an
      # .agents/hooks script on stdin.
      devShells = forAll (pkgs: {
        default = pkgs.mkShell {
          packages = [
            pkgs.python311
            pkgs.git
            pkgs.gh
            pkgs.jq
          ];
        };
      });
    };
}
