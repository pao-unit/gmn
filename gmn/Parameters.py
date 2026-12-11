# Python distribution modules
from copy import deepcopy

# Local modules
from .ParameterTable import PARAMETERS

#---------------------------------------------------------------
#---------------------------------------------------------------
class Parameters:
    '''
    Parameters object for all entities.

    Network has one. Each Node has one.

    If a node.cfg file is found read Parameters and data from it.
    If not found, use Network Parameters and data. See Node.py

    WHERE TO LOOK : the attributes and their defaults are not written
    here. Every parameter is one entry in ParameterTable.PARAMETERS, and
    __init__ sets self.<attribute> = default for each entry. To see the
    parameters, their defaults, config keys and command line flags, or to
    add one, edit gmn/ParameterTable.py. ConfigParser.ReadConfig() reads
    config file keys over these defaults, and CLI_Parser.py exposes each
    as a command line flag, from the same table.

    The values are the defaults for keys omitted from a config file :
    ReadConfig() overlays only the keys present in the file, so a partial
    config file is valid. Defaults are concrete values, not None, since
    consumers assume the type : Plot.plotColumns ( a list ),
    Node.target.isspace(), len(dataOutFile). The exceptions are chunks,
    kdWorkers and maxNodes : None is a real state there ( unset : derive
    or use the full network ).

    The Multiprocessing and Network.maxNodes values are Network level :
    Node copies of them are not consulted.
    '''

    def __init__( self ):
        '''Constructor : one attribute per ParameterTable entry'''

        for rows in PARAMETERS.values() :
            for attribute, row in rows.items() :
                # deepcopy : a list default ( validLib ) must not be shared
                setattr( self, attribute, deepcopy( row[ 'default' ] ) )

    #-----------------------------------------------------------
    #-----------------------------------------------------------
    def Print( self ):
        '''Print every parameter, by ParameterTable section'''

        print( 'Parameters: ----------------------------------', flush = True )

        for section, rows in PARAMETERS.items() :
            print( '\t', '[' + section + ']' )
            for attribute in rows :
                print( '\t', attribute, getattr( self, attribute ) )

        print( flush = True )

    #-----------------------------------------------------------
    #-----------------------------------------------------------
    def KdWorkers( self ):
        '''KDTree.query thread budget : the explicit value, else derived
           from backend so outer and inner parallelism never oversubscribe.
             serial   -> -1 : query uses all cores, node loop is serial
             parallel ->  1 : outer thread pool supplies concurrency
        '''

        if self.kdWorkers is not None :
            return self.kdWorkers

        # Derived, never stored : an unset kdWorkers stays unset
        return -1 if self.backend.lower() == 'serial' else 1
