#! /usr/bin/env python3

# Python distribution
from os  import environ

# Community
import gmn

# Local
from gmn.CLI_Parser import ParseCmdLine
from gmn.Parameters import Parameters

# Silence: Warning: Ignoring XDG_SESSION_TYPE=wayland on Gnome
environ["XDG_SESSION_TYPE"] = "xcb"

#----------------------------------------------------------------------------
#----------------------------------------------------------------------------
def main():
    '''Run GMN without a config file. Parameters set by command line args.
       Node specific parameters cannot be set. 
    '''

    args = ParseCmdLine( noConfig = True )

    if args.verbose :
        print( args )

    P = Parameters()
    P.mode            = args.mode
    P.predictionStart = args.predictionStart
    P.predictionLength= args.predictionLength
    P.outPath         = args.outPath
    P.dataOutFile     = args.dataOutFile
    P.showPlot        = args.showPlot
    P.plotType        = args.plotType
    # Parameters.plotColumns is a whitespace delimited string, as read
    # from a config file : Plot() calls plotColumns.split()
    P.plotColumns     = ' '.join( args.plotColumns )
    P.plotFile        = args.plotFile
    P.networkName     = args.networkName
    P.targetNode      = args.targetNode
    P.networkFile     = args.networkFile
    P.networkData     = args.networkData
    P.function        = args.function
    P.lib             = args.lib
    P.pred            = args.pred
    P.E               = args.E
    P.Tp              = args.Tp
    P.knn             = args.knn
    P.tau             = args.tau
    P.exclusionRadius = args.exclusionRadius
    P.validLib        = args.validLib
    P.factor          = args.factor
    P.offset          = args.offset

    # Node specific data only with config file for node
    P.nodeInfo        = ''
    P.nodeData        = ''
    P.columns         = ''
    P.target          = ''
    P.embedded        = False
    P.generateSteps   = 0

    G = gmn.GMN( args, P )
    if "generate" in P.mode.lower() :
        G.Generate() # Run GMN forward in time
    else :
        G.Forecast() # lib & pred forecast : no generation

#----------------------------------------------------------------------------
# Provide for cmd line invocation and clean module loading
if __name__ == "__main__":
    main()
