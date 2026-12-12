// Reuses every legacy assertion plus character-specific transfer/animation checks.
process.env.MIKROLET_CHARACTER_TEST = '1';
require('./Main-Map-Browser-Test.cjs');
