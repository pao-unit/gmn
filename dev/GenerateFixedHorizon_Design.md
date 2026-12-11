# GenerateFixedHorizon : Design

## Purpose

Add a new GMN model, **GenerateFixedHorizon**, to compare how well
different network structures predict a target node. Predictions are
deterministic (same data, network and parameters give the same result), so
the comparison is a plain deterministic one: RMSE and Pearson rho against
the observed values. No resampling or confidence intervals.

## Context: existing models

GMN already has two models, **Forecast** and **Generate**. Both stay
exactly as they are. They are listed only to show what the new model adds.

| Model                | Node inputs                              | Network aware       |
|----------------------|------------------------------------------|---------------------|
| Forecast             | observed data                            | direct parents only |
| Generate             | own generated history, one start,        | yes, closed loop    |
|                      | predictionLength steps                   |                     |
| GenerateFixedHorizon | observed history up to an origin, then   | yes, from horizon 2 |
| (new)                | h generated steps                        |                     |

Forecast gives a change upstream of the target's parents no path to the
target. Generate has one, but a single long free-run drifts away from the
observations, so its error mostly measures divergence.
GenerateFixedHorizon restarts from observed data at every origin in the
pred interval and scores the prediction exactly h steps later.

## Mode

A new mode value, `genfixedhorizon` (case insensitive), set in the config
like `generate` and `forecast`. The string is written explicitly where it
is tested, as `generate` and `forecast` are; there is no named constant.
No other new config keys: horizons is not a GMN parameter.

The name deliberately avoids the substring "generate", because existing code
tests the mode by substring. With this name:

- `gmn/Network.py` loads all data rows, as Forecast does. No change needed.
- `gmn/Plot.py` existing branches are not reached; plotting for this mode
  uses new functions (see Plotting).
- `apps/Run.py` and `apps/RunNoConfig.py` would otherwise fall into the
  Forecast branch, so each gets an explicit dispatch to
  `GMN.GenerateFixedHorizon()`, with a comment that the mode name must not
  contain "generate".

A test asserts this mode loads all rows while generate still truncates.

## lib and pred

lib and pred come from the existing `[EDM]` config keys.

- Both empty: use defaults and print a message. With N data rows,
  `lib = 1 floor(0.8*N)` and `pred = floor(0.8*N)+1 N`. For 1000 rows,
  lib is `1 800` and pred is `801 1000`. Message:
  `lib and pred not set : using lib 1 800, pred 801 1000 ( 80% / 20% of 1000 rows )`
- Exactly one empty: raise, naming the missing one.
- Both set: each must be a single pair, pred must start after lib ends, and
  pred must not run past the data.
- lib and pred are network level in this mode. A node.cfg that sets its own
  lib or pred differing from the network's is ignored with a message: the
  node's values are overwritten so the library is one fixed, shared set.

The defaults are applied in `GMN.GenerateFixedHorizon`, so Run.py,
RunNoConfig.py and CompareNetworks.py behave the same. Each Node holds its
own copy of Parameters made when the network is built, so the defaults and
any overwrite are written to the GMN Parameters and to every node's copy.

## Init messages

Printed at the start of `GMN.GenerateFixedHorizon`, before any compute, and
included in the output file header. None of them raises.

- Defaults for lib and pred, when applied (above).
- One line per node whose node.cfg lib or pred was ignored:
  `Node A : node.cfg lib/pred ignored ( 1 500 / 501 700 ), using lib 1 800, pred 801 1000`
- Longest directed path ending at the target, counted in edges, from the
  part of the graph that can reach the target:
  `Longest path to Out : 4 ( C D A B Out ). Use horizons >= 4 so every upstream node can reach the target.`
  If the largest requested horizon is shorter, a second line follows:
  `Requested max horizon 2 < 4 : nodes more than 2 edges from Out cannot affect it.`
- One line per node that uses the pyEDM path, with the reason (see Two
  compute paths).

A node first affects the target at the horizon equal to its shortest path to
the target; the whole structure is represented at the longest path. The
message uses the longest path. CompareNetworks prints the longest path line
per network, since each network has its own.

## Method

Inputs come from the existing config: lib, pred, E, tau, exclusionRadius,
targetNode and the data file. Row numbers are 1-based. lib is `L0 L1`, pred
is `P0 P1`, horizons are h, each at least 2.

1. The library is lib, fixed. It is passed to the EDM calls unchanged and
   never clipped or adjusted.
2. A forecast of row t at horizon h has origin o = t - h. The origin must
   satisfy o >= L1, so the frame cut at the origin still contains every
   library row. This is why pred must start after lib ends.
3. For each origin o, each node's data is reset to the observed rows 1..o.
4. Free-run: each step every node predicts the next row, as Node.Generate
   does. The step outputs of all nodes form the output row, which is
   appended to every node's data before the next step, as GMN.Generate does.
5. The target at horizon h is the output of step h. One free-run to
   max(horizons) steps serves every requested horizon.
6. Scored targets at horizon h are rows t from max(P0, L1 + h) to P1. When
   pred starts right after lib, the first h - 1 targets have no valid origin
   and are not scored.

### Time alignment

Everything is indexed by the target row t, not the origin. For horizon h,
the step-h output of origin o = t - h is stored at row t. The predictions
frame for horizon h has the observed data's time value at row t as its time
column, and the observed target is read from the same data column at the
same rows. Scoring (ComputeError) and plotting therefore see the same
alignment. Scored targets always lie inside the data (pred cannot run past
it), so no extended time values are needed. Unscored rows are absent, not
shifted: each horizon starts at its own first scored row. If the time column
holds strings or dates, the plot functions reuse the conversion in the
existing Plot code (to_datetime, falling back to an integer sequence), so
observed and predicted use the same axis.

### Two compute paths, as in Generate

The existing `kernel` setting selects the path, and `--noKernel` forces
pyEDM.

- **Kernel path**: used by a node that is Simplex, with exclusionRadius 0,
  empty validLib, no knn override, and lib starting at row 1. The library is
  built once from lib and frozen. At each origin only the short rolling
  buffer (the query state) is reset to the observed rows ending at the
  origin; the library arrays are never touched.
- **pyEDM path**: every other node (SMap, non-zero exclusionRadius,
  validLib, knn override, lib start after row 1, or --noKernel). It uses the
  truncate-and-append frame with the lib string passed to pyEDM as written
  and pred set to the last row, as Node.Generate does.

Each node that uses pyEDM gets one printed line giving the reason, for
example `Node A : pyEDM path ( lib start 5 > 1 )`. The two paths agree to
float32 tolerance.

## Interface

- `GMN.GenerateFixedHorizon(horizons=2)` in `gmn/GMN.py`. horizons is an
  int or a list, default 2. Returns the predictions per horizon (a time
  column plus the node columns over the scored targets) and a score table
  (node, horizon, n, RMSE, rho). It does not write output data files and
  does not plot.
- `Node.GenerateFixedHorizon(lastDataOut)` in `gmn/Generate.py`. Simplex
  and SMap only; other function types raise RuntimeError, as Forecast.py
  does. Both methods are imported into their classes like Generate.
- `apps/Run.py` and `apps/RunNoConfig.py` run the mode with the default
  horizon, print the score table, and plot if requested (see Plotting).
- `apps/CompareNetworks.py`:
  `CompareNetworks.py -i config.cfg -NW netA.pkl netB.pkl [--horizons 2 3 5] [-o results.txt] [-P] [-M] [-F base.png]`
  The config must set `mode = genfixedhorizon`; otherwise it raises. The
  config is read once and only the network file changes per run.

## Plotting

No plot is made unless requested.

- **Predictions plot**: a grid of independent panels, one row per horizon
  and one column per network. Each panel shows the observed target over the
  scored targets and that one network's prediction, with the network label,
  rho and RMSE in the panel title. The y axis is shared across all panels
  so heights compare, and the x axis is shared within a row. The shared plot
  function takes a dictionary of results by network label, so Run.py passes
  one network (a single column) and CompareNetworks passes several. `-C`
  selects nodes other than the target, one figure per node; the default is
  the target.
- **Metrics plot** (CompareNetworks only): two panels, RMSE and rho, for the
  target node. The x axis is the networks by short name N1, N2, ... in -NW order, with
  grouped bars per horizon. A full-width strip below the panels maps each
  short name to the actual network name. Predictions, graph and text output
  keep the actual names. All figures use constrained layout, so titles stay
  visible when the window is resized, and graph panels are square. Network
  file names (without extension) must be distinct; CompareNetworks raises
  otherwise.
- **Network graph plot** (CompareNetworks only, `-G`): one figure, one panel
  per network, drawn with networkx as a directed graph, target in red,
  panel title with label, node and edge counts and longest path.
  `--layout` is one of spring (default), circular, kamada_kawai, shell,
  spectral, arf, spiral, forceatlas2 (table in `gmn/Common.py`; seeded where
  the layout takes a seed). If the union of the networks has at most 500
  nodes one layout of the union is shared by all panels, otherwise each
  network gets its own layout. `--noLabels` hides node labels. `-F base.png`
  also writes `base_graphs.png`.
- **Flags**:
  - Run.py and RunNoConfig.py reuse the existing `-P`, `-C` and `-F`
    options and the config `showPlot` and `plotFile`, like the other
    modes. `plotType` is ignored here.
  - CompareNetworks.py: `-P` predictions plot, `-M` metrics plot,
    `-F base.png` to save. With `-F` it writes `base_predictions.png` and
    `base_metrics.png`, and the extension sets the format. Without `-F` it
    shows the figures. It ignores the config showPlot.
- The plot functions are new functions in `gmn/Plot.py`; the existing
  branches are untouched.

## Output

Text only. Printed to stdout; with `-o` the same text is also written to the
file. There is no CSV. Values below are placeholders.

```
GenerateFixedHorizon network comparison
config     : config/ABCD_Out.cfg
data       : data/TestData_ABCD.csv
lib        : 1 700        pred : 701 1000
E          : 5            tau  : -3        exclusionRadius : 0
target     : Out
horizons   : 2 3
networks   : ABCD_CCM   ABCD_noD   Out_only
run time   : x.x s      x.x s      x.x s
longest    : 4          3          0        (path to Out, edges)
Node A : pyEDM path ( ... )            (only for nodes that fall back)
Node B : node.cfg lib/pred ignored ... (only when it applies)

Horizon 2
                      ABCD_CCM          ABCD_noD          Out_only
node       n        RMSE     rho      RMSE     rho      RMSE     rho
A          299    x.xxxx  x.xxxx    x.xxxx  x.xxxx         -       -
D          299    x.xxxx  x.xxxx         -       -         -       -
Out *      299    x.xxxx  x.xxxx    x.xxxx  x.xxxx    x.xxxx  x.xxxx

Target Out RMSE, best first : ABCD_noD ( x.xxxx )  ABCD_CCM ( x.xxxx ) ...
```

- The header prints the lib and pred actually used, which matters when the
  defaults apply, and the init messages above. Per-network run time is
  measured around each network's GenerateFixedHorizon call.
- One table per horizon. Rows are the union of the networks' nodes, the
  target is marked `*`, and a node missing from a network shows `-`.
- n is shown once per row because every network is scored on the same
  targets.
- RMSE and rho come from pyEDM ComputeError. Only the target node is
  ranked.

## Rules (raise with a clear message)

- any horizon below 2: horizon 1 is Forecast, use Forecast
- exactly one of lib and pred empty (both empty uses the defaults above)
- lib or pred not a single pair
- pred starts at or before the end of lib
- scored n below 20 at any requested horizon (constant MIN_SCORED_TARGETS)
- pred extends past the data

A node.cfg lib or pred that differs is not an error; it is ignored with a
message. The 80% default fraction is a named constant next to
MIN_SCORED_TARGETS in `gmn/Common.py`. The 20 floor also applies to the
defaults, so a data set under about 100 rows raises.

## Scoring

pyEDM `ComputeError(obs, pred)` per node and horizon, against that node's
observed column, over the scored targets. Only rho and RMSE are used. n is
reported. Target node RMSE is the primary comparison.

## Files

- New: `apps/CompareNetworks.py`, `tests/test_generate_fixed_horizon.py`
- Modified:
  - `gmn/Generate.py` (new function)
  - `gmn/GMN.py` (new method only)
  - `gmn/Auxiliary.py` (helpers: Horizons, ParsePair, ResolveLibPred,
    LongestPathLines)
  - `gmn/Common.py` (constants LIB_FRACTION, MIN_SCORED_TARGETS)
  - `gmn/Node.py` (import; relaxed KernelSetup guard and library end taken
    from lib for this mode)
  - `gmn/KernelData.py` (small method to reset the query buffer at an
    origin)
  - `gmn/Plot.py` (new plot functions only)
  - `apps/Run.py` and `apps/RunNoConfig.py` (dispatch and plot calls)
  - `gmn/CLI_Parser.py` (mode help text)
  - `doc/docs/parameters.md`
- Unchanged: `SimplexKernel.py`, `Network.py`,
  `ConfigParser.py`, `Parameters.py`. Generate and Forecast behavior is
  unchanged.

## Tests

1. h = 2 at the first origin equals Generate with kernel = False.
2. The longest-path message is correct for a known graph, including the
   second line when the horizon is too short.
3. A node frame holds only observed rows up to its origin plus appended
   generated rows.
4. The plot functions run headless and produce the expected panel grid
   (horizons x networks) and series; -F writes the files; no figure is
   created without a plot flag. For each horizon the plotted x values of the
   predicted series equal the observed target's x values at those rows, and
   row t holds the step-h output of origin t - h.
5. Generate and Forecast output is unchanged.

Not covered by automated tests, by decision: kernel versus pyEDM agreement,
the rule checks, scored target counts, the node.cfg overwrite, and the mode
data loading.

## Limits

- Simplex and SMap only, and a single lib and pred pair.
- Plots cover the target node, or the nodes chosen with -C.
- pyEDM cost applies only to nodes that fall back: one kd-tree per call,
  about origins x max horizon x nodes calls. Not yet measured.
- Horizons 2 or more only. Upstream structure shows from horizon 2, and
  longer paths need longer horizons.
- Skill measures predictive usefulness for the target, not whether an edge
  is real.

## CompareNetworks -v and -L

- `-v --verbose`: status line per stage on stderr ( build, run, render, output ) with elapsed seconds. Not passed to GMN. The layout timing prints only with `-v`.
- `-L --plotLimit N` ( default 12, `PLOT_LIMIT` in Common.py, 0 = no limit ): the prediction and graph plots show the first N networks in `-NW` order and a stderr note says so. Metrics and text are not limited.

## CompareNetworks without a config file

- `ParseCmdLine( app = 'compare' )` adds the CompareNetworks arguments ( `-NW --networks`, `--horizons`, `-M`, `-G`, `--layout`, `--noLabels`, `-L` ) and the Parameters arguments as an alternative to `-i` ( `-tn` and `-nd` required, mode defaults to genfixedhorizon, no `-nf` ). `-i` with a Parameters argument is an error.
- `ArgsToParameters( args )` in CLI_Parser.py is the argparse to Parameters copy, used by RunNoConfig.py and CompareNetworks.py.
- Run.py and RunNoConfig.py dispatch on exact mode: generate, genfixedhorizon, forecast, else ValueError.

## Parameters and the command line

- `gmn/ParameterTable.py` holds `PARAMETERS`, one entry per parameter ( section, attribute, default, type, short flag, help ). `Parameters`, `ConfigMap` and the CLI flags are generated from it.
- Precedence: default, then config file, then command line flag ( `ApplyArgs`, all parameters with a flag ). A bool has `--x` and `--noX`.
- `CLI_Parser.py` has the `CLI_OPTIONS` table for options that are not parameters. `ArgsToParameters` is removed: `Run.py`, `RunNoConfig.py` and `CompareNetworks.py` build `Parameters` and call `ApplyArgs`.

## Plot and output settings ( stage 3 )

- One name per setting, in `ParameterTable` section `[I/O]`: `dataOutFile` ( -o ), `round` ( -r ), `showPlot` ( -P ), `plotType`, `plotColumns` ( -C, a list ), `plotFile` ( -F ), `figureSize` ( -fs, a list of 2 floats ). The old run flags `--Plot`, `--StatePlot`, `--PlotFile`, `--PlotColumns`, `--FigureSize`, `--outputFile` are removed ; `-S --statePlot` is shorthand for `--plotType state --showPlot`.
- `Plot()`, `GMN.Output()` and `PlotFixedHorizon()` read `Parameters` only. `dataOutFile` and `plotFile` are written in `outPath` ( an absolute path is used as is ).
- A list parameter has `items` ( str, int, float ) and an optional `count` in the table.
- CompareNetworks: `-P --plotPredictions`, `-o --reportFile`, `-F --plotFile` ( base name ).

## WriteConfigs ( stage 4 )

- `WriteConfigs.py` uses `ParseCmdLine( app = 'writeConfigs', defaults = TEMPLATE )`: the parameter flags of the other apps, with `--E` and `--tau` as lists and `--baseFileStr`. `TEMPLATE` holds its ABCD test values and is shown in `-h` through the `defaults` argument.
- Config files are written from `Parameters` by looping over `PARAMETERS`, so every parameter appears ; there is no hand-written template. Only `mode` differs from the previous output ( `generate`, not `Generate` ).

## Per-app flags ( apps field )

- Each `PARAMETERS` entry and each `CLI_OPTIONS` row has an optional `apps` field ( default all of `APPS`: run, runNoConfig, runDir, compare, writeConfigs ). `ParseCmdLine( app = ... )` builds a parser from the entries whose apps include it, so an app's `-h` lists only its own flags and no empty group.
- `cli = False` marks parameters nothing reads ( networkName, nodeInfo, nodeData, libSizes, sample, random, includeData, seed, offset ) : config keys only, reserved for future use.
- Shorthands `NOT_COMPARE` and `NOT_WRITECONFIGS` in ParameterTable.py keep the `apps` fields short. `--configDir` and `--threads` are runDir options, `--configFile` is run and compare. CLI_OPTIONS rows are checked at import ( unknown group or app ). WriteConfigs.py holds its own sweep defaults ( `SWEEP` ) and shows them in `-h` through `defaults`.
- Tests: `tests/test_cli_parser.py` ( table, precedence, per-app parsers ).
