// Commit message rules, read by the commitlint pre-commit hook and by the
// "Lint Commit Messages" workflow. The workflow's action only loads a
// JavaScript config written as an ES module, hence the .mjs extension.
//
// Possible types:
//   fix:      A bug fix. Correlates with PATCH in SemVer
//   feat:     A new feature. Correlates with MINOR in SemVer
//   docs:     Documentation only changes
//   style:    Changes that do not affect the meaning of the code (white-space, format)
//   refactor: A code change that neither fixes a bug nor adds a feature
//   perf:     A code change that improves performance
//   test:     Adding missing or correcting existing tests
//   build:    Changes that affect the build system or external dependencies
//   ci:       Changes to our CI configuration files and scripts
//   chore:    Other changes that don't modify src or test files
//   update:   Updates the code base and breaks backward compatibility
export default {
  extends: ['@commitlint/config-conventional'],
  rules: {
    'header-max-length': [1, 'always', 72],
    'type-enum': [
      2,
      'always',
      [
        'fix',
        'feat',
        'docs',
        'style',
        'refactor',
        'perf',
        'test',
        'build',
        'ci',
        'chore',
        'update',
      ],
    ],
  },
  // pre-commit.ci writes its own messages (autoupdate, autofix; see
  // .pre-commit-config.yaml). Its autoupdate body has one line per hook
  // with two URLs, longer than the 100 characters that commitlint 19
  // (bundled in the workflow's action) allows.
  ignores: [(message) => message.startsWith('ci(pre-commit.ci):')],
};
