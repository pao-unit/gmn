## Parameters

The `GMN.Parameters` object is a mapping of configuration file parameters. A single configuration file can be provided in the `GMN` constructor or command line argument in which case each `Node` in the `Network` will inherit the same configuration file and parameters across the network.

`Node` specific configuration can be supplied, for example, if a `Node` is named `node_1` and if a file named `node_1.cfg` is found in the `Network.path` then `node_1` will load the `node_1.cfg` file to apply parameters to the `Node`.

 `[EDM]` parameters are defined in [EDM Parameters](https://sugiharalab.github.io/EDM_Documentation/parameters/).

The run-time tuning parameters ( `backend`, `kernel`, `cores`, `chunks`, `kdWorkers`, `maxNodes` ) are `Parameters`, not constructor arguments. Precedence is `Parameters` default, then the configuration file, then an explicit command line flag. They are Network level: a `node.cfg` value for them is not consulted. `chunks`, `kdWorkers` and `maxNodes` are `None` when unset: `chunks` defaults to 4 x `cores`, `kdWorkers` is derived from `backend`, and `maxNodes` uses the full network.

`maxNodes` replaces the network with its first `maxNodes` nodes in the order they appear in the network graph, plus `targetNode` if it is not among them. Connections to dropped nodes are removed.

### Configuration File

```python
[GMN]
mode             = Generate
predictionStart  = 700
predictionLength = 300
backend          = serial
kernel           = True

[I/O]
outPath          = ../output
dataOutFile      =
showPlot         = True
plotType         = state
plotColumns      = Out A B C D
plotFile         =

[Multiprocessing]
# cores     : compute threads ( default 4 )
# chunks    : node dispatch chunks per step ( default 4 x cores )
# kdWorkers : KDTree.query workers ( default : derived from backend )
#cores      = 4
#chunks     =
#kdWorkers  =

[Network]
name       = ABCD 4 Driver
targetNode = Out
file       = ../network/ABCD_Test/ABCD_Network_E3_T0_tau-1_CMI.pkl
data       = ../data/TestData_ABCD.csv
# maxNodes : use only the first maxNodes nodes of the network ( plus
# targetNode if needed ) ; unset uses the full network
#maxNodes   =

[Node]
info       = Node description
function   = Simplex
# If node.cfg found in configPath: read config, Node.data replaces Network.data
configPath = 
data       = 

[EDM]
# lib & pred are set to lib = [1, N-(E-1)tau]; pred = [N-1, N]
# where N = Network.predictionStart; unless overriden here:
lib             = 
pred            = 
E               = 7
Tp              = 1
knn             = 0
tau             = -3
theta           = 3
exclusionRadius = 0
# columns are set to node inputs plus the node itself
# target to the node itself; unless overriden here:
columns         = 
target          = 
solver          = 
# embedded False : node input is mixed-multivariate according to E,tau
# embedded True  : node input is multivariate no time delays
embedded        = False
validLib        = 
generateSteps   = 0
libSizes        = 
sample          = 0
random          = False
includeData     = False
seed            = 0

[Scale]
factor          = 1
offset          = 0
```
