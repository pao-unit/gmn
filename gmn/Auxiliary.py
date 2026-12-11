'''
Functions
1. ReadDataFrame() read pandas DataFrame
2. TimeExtension() for DataFrame time column. Needs refactor.
3. TestTimeExtension()
4. Horizons(), ParsePair(), ResolveLibPred(), LongestPathLines() for
   GMN.GenerateFixedHorizon()
'''

# Python distribution modules
from datetime import date, datetime, time
from sys      import stderr
from inspect  import signature
from math     import floor

# Community modules
from pandas   import Series, read_csv, read_feather, read_pickle
from networkx import ancestors, dag_longest_path

# Local modules
from .Common import ( LIB_FRACTION, LIB_FRACTION_EPSILON, GRAPH_LAYOUTS,
                      GRAPH_LAYOUT_SEED )

#-----------------------------------------------------------
#-----------------------------------------------------------
def ReadDataFrame( file, usecols = None, index_col = None, verbose = False ) :
    '''Read pandas DataFrame from file.
       File extension can be .csv .feather .gz .xz
    '''

    if '.csv' in file[-4:] :
        data = read_csv( file, index_col = index_col, usecols = usecols )
    elif '.feather' in file[-8:] :
        data = read_feather( file )
    elif '.gz' in file[-3:] or '.xz' in file[-3:]:
        data = read_pickle( file )
    else :
        errMsg = "ReadDataFrame(): file " + file +\
            " must be .csv, .feather, .gz, .xz pandas DataFrame"
        raise RuntimeError( errMsg )

    if verbose :
        print( f'ReadDataFrame(): {file} : {data.shape}', flush = True )

    return data

#-----------------------------------------------------------
#-----------------------------------------------------------
def TimeExtension( times, length = 1, verbose = False ) :
    '''Try to create length time values past times[-1]
       times must be at least length 2
       Classes probed : datetime.datetime, datetime.date
                        datetime.time, int, float
       If times are not recognized (str) return int sequence
    '''

    if len( times ) < 2 :
        raise RuntimeError( "times must have at least 2 elements." )

    if isinstance( times, Series ):
        times = times.array

    lastValue = None
    deltaTime = None

    # Classify time, get lastValue, compute deltaTime
    isDateTime = False
    isDate     = False
    isTime     = False
    isInt      = False
    isFloat    = False

    # datetime.date 
    isDate = isinstance( times[-1], date ) # True / False
    if isDate:
        lastValue = times[-1] # is date class
        deltaTime = times[-1] - times[-2]
    else:
        try: d = date.fromisoformat( str( times[-1] ) )
        except ValueError: pass
        else:
            isDate    = True;
            lastValue = d
            deltaTime = d - date.fromisoformat( str( times[-2] ) )

    # datetime.date time 
    if not isDate:
        isDateTime = isinstance( times[-1], datetime )
        if isDateTime:
            lastValue = times[-1] # is datetime class
            deltaTime = times[-1] - times[-2]
        else:
            try: dt = datetime.fromisoformat( str( times[-1] ) )
            except ValueError: pass
            else:
                isDateTime = True
                lastValue  = dt
                deltaTime  = dt - datetime.fromisoformat( str( times[-2] ) )

    # int
    if not isDate and not isDateTime:
        isInt = isinstance( times[-1], int )
        if isInt:
            lastValue = times[-1] # int
            deltaTime = times[-1] - times[-2]
        else:
            try: int( str( times[-1] ) )
            except ValueError: pass
            else:
                isInt     = True
                lastValue = int( str( times[-1] ) )
                deltaTime = int( str( times[-1] ) ) - int( str( times[-2] ) )

    # float
    if not isDate and not isDateTime and not isInt:
        isFloat = isinstance( times[-1], float )
        if isFloat:
            lastValue = times[-1] # float
            deltaTime = times[-1] - times[-2]
        else:
            try: float( str( times[-1] ) )
            except ValueError: pass
            else:
                isFloat   = True
                lastValue = float( str(times[-1]) )
                deltaTime = float( str(times[-1]) ) - float( str(times[-2]) )

    # time is last since 10, 12 will be converted to valid time objects
    # time is PITA since can't add, subtract time (midnight rollover issue)
    # and can't add/subtract timedelta. 
    if not isDate and not isDateTime and not isInt and not isFloat:
        isTime = isinstance( times[-1], time )
        if isTime:
            # Can't subtract two time objects... convert to datetime
            date_     = date.fromisoformat( '2000-01-01' )
            dtime     = datetime( 2000, 1, 1 )
            dtime1    = dtime.combine( date_, times[-1] )
            dtime2    = dtime.combine( date_, times[-2] )
            deltaTime = dtime1 - dtime2
            lastValue = dtime1 # set to datetime instead of time for +timedelta

        else:
            try:
                t1 = time.fromisoformat( str( times[-1] ) )
                t2 = time.fromisoformat( str( times[-2] ) )
            except ValueError: pass
            else:
                isTime    = True
                # Can't subtract two time objects... convert to datetime
                date_     = date.fromisoformat( '2000-01-01' )
                dtime     = datetime( 2000, 1, 1 )
                dtime1    = dtime.combine( date_, t1 )
                dtime2    = dtime.combine( date_, t2 )
                deltaTime = dtime1 - dtime2
                lastValue = dtime1 # datetime instead of time for +timedelta
            
    if not isDate and not isDateTime and not isInt \
       and not isFloat and not isTime:
        # Failed to convert
        lastValue = 0
        deltaTime = 1

    if verbose:
        msg = f'TimeExtension():\n  isDateTime {isDateTime}  isDate {isDate}' +\
              f'  isTime {isTime}  isInt {isInt}  isFloat {isFloat}'
        print( f'{msg}\n  lastValue: {lastValue}', flush = True )

    # New vector of length
    newTime = [lastValue] * length

    for i in range( length ):
        if isTime:
            # time (lastValue) was converted to a datetime for timedelta
            # Ignore the bogus date, just take the time
            newTime_     = lastValue + deltaTime
            newTime[ i ] = time( hour   = newTime_.hour,
                                 minute = newTime_.minute,
                                 second = newTime_.second )
            lastValue    = newTime_
        else :
            newTime[ i ] = lastValue + deltaTime
            lastValue    = newTime[ i ]

    if verbose:
        print( f'  newTime: {newTime}', flush = True )

    return newTime

#-----------------------------------------------------------
#
#-----------------------------------------------------------
def TestTimeExtension( length = 3 ) :
    ''' '''

    dt  = datetime.fromisoformat( '2000-01-31 12:00:30' )
    dt2 = datetime.fromisoformat( '2000-02-01 12:00:30' )
    d   = date.fromisoformat( '2000-01-31' )
    d2  = date.fromisoformat( '2000-02-02' )
    t   = time.fromisoformat( '12:00:30' )
    t2  = time.fromisoformat( '12:00:35' )
    i   = 122
    i2  = 123
    f   = 10.1
    f2  = 10.6

    TimeExtension( [ dt, dt2 ], length, True ) # why date object ? subclass ?
    TimeExtension( [ d, d2 ],   length, True )
    TimeExtension( [ t, t2 ],   length, True )
    TimeExtension( [ i, i2 ],   length, True )
    TimeExtension( [ f, f2 ],   length, True )

    print()

    TimeExtension( ['2000-01-31 12:00:30','2000-01-31 12:00:35'], length, True )
    TimeExtension( ['2000-01-31','2000-02-01'], length, True )
    TimeExtension( ['12:00:30','12:00:31'], length, True )
    TimeExtension( ['12','13','14'], length, True )
    TimeExtension( ['1.0','1.1','1.2'], length, True )
    TimeExtension( ['X','Y'], length, True )

#-----------------------------------------------------------------------
def Horizons( horizons ):
    '''Sorted unique list of int horizons from an int, a string such as
       "5 10 30" ( whitespace or comma separated ) or a list of ints.'''

    if isinstance( horizons, str ) :
        horizons = horizons.replace( ',', ' ' ).split()
    elif not hasattr( horizons, '__iter__' ) :
        horizons = [ horizons ]

    hList = sorted( { int( h ) for h in horizons } )

    if not hList or hList[ 0 ] < 2 :
        raise ValueError( 'GMN.GenerateFixedHorizon(): horizon must be >= 2.'
                          ' Horizon 1 is Forecast : use Forecast.' )

    return hList

#-----------------------------------------------------------------------
def ParsePair( text, name ):
    '''Parse a "start end" lib or pred string into two ints.'''

    try :
        values = [ int( x ) for x in text.split() ]
    except ValueError :
        values = []

    if len( values ) != 2 :
        raise ValueError( 'GMN.GenerateFixedHorizon(): ' + name +
                          ' must be a single "start end" pair : ' +
                          repr( text ) )

    return values

#-----------------------------------------------------------------------
def ResolveLibPred( lib, pred, nRows, messages ):
    '''lib & pred rows for GenerateFixedHorizon : ( L0, L1, P0, P1 ).

    Both empty : defaults lib 1 floor( LIB_FRACTION * N ), pred the rest,
    with a message appended to messages. One empty, a pair that is not
    a pair, pred not after lib, or pred past the data : raise.'''

    libSet  = len( lib.split() )  > 0
    predSet = len( pred.split() ) > 0

    if not libSet and not predSet :
        L1  = int( floor( LIB_FRACTION * nRows + LIB_FRACTION_EPSILON ) )
        pct = int( round( LIB_FRACTION * 100 ) )
        messages.append( f'lib and pred not set : using lib 1 {L1}, '
                         f'pred {L1 + 1} {nRows} ( {pct}% / {100 - pct}% '
                         f'of {nRows} rows )' )
        return 1, L1, L1 + 1, nRows

    if libSet != predSet :
        raise ValueError( 'GMN.GenerateFixedHorizon(): ' +
                          ( 'pred' if libSet else 'lib' ) +
                          ' is empty : set both lib and pred, or neither.' )

    L0, L1 = ParsePair( lib,  'lib'  )
    P0, P1 = ParsePair( pred, 'pred' )

    if L0 < 1 or L1 < L0 :
        raise ValueError( 'GMN.GenerateFixedHorizon(): invalid lib ' + lib )
    if P0 <= L1 :
        raise ValueError( f'GMN.GenerateFixedHorizon(): pred {pred} must '
                          f'start after lib ends ( {L1} ).' )
    if P1 < P0 or P1 > nRows :
        raise ValueError( f'GMN.GenerateFixedHorizon(): pred {pred} is '
                          f'invalid or past the data ( {nRows} rows ).' )

    return L0, L1, P0, P1

#-----------------------------------------------------------------------
def LongestPathLines( graph, target, maxHorizon ):
    '''Longest directed path ending at target, from the part of graph
       that can reach it. Returns ( edges, [ message lines ] ).'''

    keep  = ancestors( graph, target ) | { target }
    path  = dag_longest_path( graph.subgraph( keep ) )
    edges = len( path ) - 1
    text  = ' '.join( str( n ) for n in path )

    if edges == 0 :
        return edges, [ f'Longest path to {target} : 0 ( {text} ).' ]

    lines = [ f'Longest path to {target} : {edges} ( {text} ). Use '
              f'horizons >= {edges} so every upstream node can reach the '
              f'target.' ]

    if maxHorizon < edges :
        lines.append( f'Requested max horizon {maxHorizon} < {edges} : '
                      f'nodes more than {maxHorizon} edges from {target} '
                      f'cannot affect it.' )

    return edges, lines

#-----------------------------------------------------------------------
def GraphLayout( graph, layout, verbose = False ):
    '''Node positions { node : ( x, y ) } of graph from the named
       networkx layout. Layouts that take a seed get GRAPH_LAYOUT_SEED so
       the figure is repeatable. Unknown name raises, listing valid ones.'''

    if layout not in GRAPH_LAYOUTS :
        raise ValueError( 'Unknown layout ' + repr( layout ) + ' : use ' +
                          ' '.join( GRAPH_LAYOUTS ) )

    Layout = GRAPH_LAYOUTS[ layout ]
    kwargs = {}

    if 'seed' in signature( Layout ).parameters :
        kwargs[ 'seed' ] = GRAPH_LAYOUT_SEED

    start     = datetime.now()
    positions = Layout( graph, **kwargs )

    # Timing is a status message : only when asked, on stderr
    if verbose :
        print( f'{layout} layout of {len( graph )} nodes : '
               f'{( datetime.now() - start ).total_seconds():.2f} s',
               file = stderr, flush = True )

    return positions

#-------------------------------------------------------------------
def Status( enable, message, startTime ):
    '''Print a stage status line "[ seconds s ] message" to stderr when
       enable. stderr keeps stdout ( results text ) clean for pipes.'''

    if enable :
        elapsed = ( datetime.now() - startTime ).total_seconds()
        print( f'[ {elapsed:6.1f} s ] {message}', file = stderr, flush = True )
