from __future__ import annotations
import sqlite3

class DB_Output_PitchValueAggregation:
	__slots__ = ('model','gameId','pitchId','ModelYear','Year','LevelId','mlbId','stuffCalledStrike','stuffBall','stuffHBP','stuffSwing','stuffWhiff','stuffFoul','stuffInPlay','stuffInPlayExpected','stuffWildPitch','combinedCalledStrike','combinedBall','combinedHBP','combinedSwing','combinedWhiff','combinedFoul','combinedInPlay','combinedInPlayExpected','combinedWildPitch','stuffRuns','combinedRuns','stuffBinRuns','locBinRuns','sitBinRuns')

	def __init__(self, values : tuple[any]):
		self.model = values[0]
		self.gameId = values[1]
		self.pitchId = values[2]
		self.ModelYear = values[3]
		self.Year = values[4]
		self.LevelId = values[5]
		self.mlbId = values[6]
		self.stuffCalledStrike = values[7]
		self.stuffBall = values[8]
		self.stuffHBP = values[9]
		self.stuffSwing = values[10]
		self.stuffWhiff = values[11]
		self.stuffFoul = values[12]
		self.stuffInPlay = values[13]
		self.stuffInPlayExpected = values[14]
		self.stuffWildPitch = values[15]
		self.combinedCalledStrike = values[16]
		self.combinedBall = values[17]
		self.combinedHBP = values[18]
		self.combinedSwing = values[19]
		self.combinedWhiff = values[20]
		self.combinedFoul = values[21]
		self.combinedInPlay = values[22]
		self.combinedInPlayExpected = values[23]
		self.combinedWildPitch = values[24]
		self.stuffRuns = values[25]
		self.combinedRuns = values[26]
		self.stuffBinRuns = values[27]
		self.locBinRuns = values[28]
		self.sitBinRuns = values[29]

	NUM_ELEMENTS = 30

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.model,self.gameId,self.pitchId,self.ModelYear,self.Year,self.LevelId,self.mlbId,self.stuffCalledStrike,self.stuffBall,self.stuffHBP,self.stuffSwing,self.stuffWhiff,self.stuffFoul,self.stuffInPlay,self.stuffInPlayExpected,self.stuffWildPitch,self.combinedCalledStrike,self.combinedBall,self.combinedHBP,self.combinedSwing,self.combinedWhiff,self.combinedFoul,self.combinedInPlay,self.combinedInPlayExpected,self.combinedWildPitch,self.stuffRuns,self.combinedRuns,self.stuffBinRuns,self.locBinRuns,self.sitBinRuns)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_Output_PitchValueAggregation]:
		items = cursor.execute("SELECT * FROM Output_PitchValueAggregation " + conditional, values).fetchall()
		return [DB_Output_PitchValueAggregation(i) for i in items]


##############################################################################################
class DB_Models_PitchValue:
	__slots__ = ('Id','Name')

	def __init__(self, values : tuple[any]):
		self.Id = values[0]
		self.Name = values[1]

	NUM_ELEMENTS = 2

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.Id,self.Name)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_Models_PitchValue]:
		items = cursor.execute("SELECT * FROM Models_PitchValue " + conditional, values).fetchall()
		return [DB_Models_PitchValue(i) for i in items]


##############################################################################################
class DB_ModelTrainingHistory_PitchValue:
	__slots__ = ('ModelId','Year','ModelRun','TestStuffResult','TestStuffSwing','TestStuffInplay','TestStuffWildPitch','TestCombinedResult','TestCombinedSwing','TestCombinedInplay','TestCombinedWildPitch','ValSeenStuffResult','ValSeenStuffSwing','ValSeenStuffInplay','ValSeenStuffWildPitch','ValSeenCombinedResult','ValSeenCombinedSwing','ValSeenCombinedInplay','ValSeenCombinedWildPitch','ValUnseenStuffResult','ValUnseenStuffSwing','ValUnseenStuffInplay','ValUnseenStuffWildPitch','ValUnseenCombinedResult','ValUnseenCombinedSwing','ValUnseenCombinedInplay','ValUnseenCombinedWildPitch')

	def __init__(self, values : tuple[any]):
		self.ModelId = values[0]
		self.Year = values[1]
		self.ModelRun = values[2]
		self.TestStuffResult = values[3]
		self.TestStuffSwing = values[4]
		self.TestStuffInplay = values[5]
		self.TestStuffWildPitch = values[6]
		self.TestCombinedResult = values[7]
		self.TestCombinedSwing = values[8]
		self.TestCombinedInplay = values[9]
		self.TestCombinedWildPitch = values[10]
		self.ValSeenStuffResult = values[11]
		self.ValSeenStuffSwing = values[12]
		self.ValSeenStuffInplay = values[13]
		self.ValSeenStuffWildPitch = values[14]
		self.ValSeenCombinedResult = values[15]
		self.ValSeenCombinedSwing = values[16]
		self.ValSeenCombinedInplay = values[17]
		self.ValSeenCombinedWildPitch = values[18]
		self.ValUnseenStuffResult = values[19]
		self.ValUnseenStuffSwing = values[20]
		self.ValUnseenStuffInplay = values[21]
		self.ValUnseenStuffWildPitch = values[22]
		self.ValUnseenCombinedResult = values[23]
		self.ValUnseenCombinedSwing = values[24]
		self.ValUnseenCombinedInplay = values[25]
		self.ValUnseenCombinedWildPitch = values[26]

	NUM_ELEMENTS = 27

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.ModelId,self.Year,self.ModelRun,self.TestStuffResult,self.TestStuffSwing,self.TestStuffInplay,self.TestStuffWildPitch,self.TestCombinedResult,self.TestCombinedSwing,self.TestCombinedInplay,self.TestCombinedWildPitch,self.ValSeenStuffResult,self.ValSeenStuffSwing,self.ValSeenStuffInplay,self.ValSeenStuffWildPitch,self.ValSeenCombinedResult,self.ValSeenCombinedSwing,self.ValSeenCombinedInplay,self.ValSeenCombinedWildPitch,self.ValUnseenStuffResult,self.ValUnseenStuffSwing,self.ValUnseenStuffInplay,self.ValUnseenStuffWildPitch,self.ValUnseenCombinedResult,self.ValUnseenCombinedSwing,self.ValUnseenCombinedInplay,self.ValUnseenCombinedWildPitch)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_ModelTrainingHistory_PitchValue]:
		items = cursor.execute("SELECT * FROM ModelTrainingHistory_PitchValue " + conditional, values).fetchall()
		return [DB_ModelTrainingHistory_PitchValue(i) for i in items]


##############################################################################################
class DB_PlayersInTrainingData:
	__slots__ = ('mlbId','modelId','Year','modelRun','isTrain')

	def __init__(self, values : tuple[any]):
		self.mlbId = values[0]
		self.modelId = values[1]
		self.Year = values[2]
		self.modelRun = values[3]
		self.isTrain = values[4]

	NUM_ELEMENTS = 5

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.mlbId,self.modelId,self.Year,self.modelRun,self.isTrain)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_PlayersInTrainingData]:
		items = cursor.execute("SELECT * FROM PlayersInTrainingData " + conditional, values).fetchall()
		return [DB_PlayersInTrainingData(i) for i in items]


##############################################################################################
class DB_YearLeagueDeviations:
	__slots__ = ('ModelId','Year','Balls','Strikes','StuffDev')

	def __init__(self, values : tuple[any]):
		self.ModelId = values[0]
		self.Year = values[1]
		self.Balls = values[2]
		self.Strikes = values[3]
		self.StuffDev = values[4]

	NUM_ELEMENTS = 5

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.ModelId,self.Year,self.Balls,self.Strikes,self.StuffDev)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_YearLeagueDeviations]:
		items = cursor.execute("SELECT * FROM YearLeagueDeviations " + conditional, values).fetchall()
		return [DB_YearLeagueDeviations(i) for i in items]


##############################################################################################
class DB_YearPitcherDeviations:
	__slots__ = ('ModelId','Year','ScoreDev','MeanCountDev','NumQualified')

	def __init__(self, values : tuple[any]):
		self.ModelId = values[0]
		self.Year = values[1]
		self.ScoreDev = values[2]
		self.MeanCountDev = values[3]
		self.NumQualified = values[4]

	NUM_ELEMENTS = 5

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.ModelId,self.Year,self.ScoreDev,self.MeanCountDev,self.NumQualified)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_YearPitcherDeviations]:
		items = cursor.execute("SELECT * FROM YearPitcherDeviations " + conditional, values).fetchall()
		return [DB_YearPitcherDeviations(i) for i in items]


##############################################################################################
class DB_PitcherStuff:
	__slots__ = ('MlbId','Year','Month','ModelId','GameId','PitchType','Scenario','NumPitches','NumStuffPitches','CountLeverage','PitchPlus','ActualPlus','StuffPlus','LocationPlus','SituationPlus','Vel','BreakHoriz','BreakVert')

	def __init__(self, values : tuple[any]):
		self.MlbId = values[0]
		self.Year = values[1]
		self.Month = values[2]
		self.ModelId = values[3]
		self.GameId = values[4]
		self.PitchType = values[5]
		self.Scenario = values[6]
		self.NumPitches = values[7]
		self.NumStuffPitches = values[8]
		self.CountLeverage = values[9]
		self.PitchPlus = values[10]
		self.ActualPlus = values[11]
		self.StuffPlus = values[12]
		self.LocationPlus = values[13]
		self.SituationPlus = values[14]
		self.Vel = values[15]
		self.BreakHoriz = values[16]
		self.BreakVert = values[17]

	NUM_ELEMENTS = 18

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.MlbId,self.Year,self.Month,self.ModelId,self.GameId,self.PitchType,self.Scenario,self.NumPitches,self.NumStuffPitches,self.CountLeverage,self.PitchPlus,self.ActualPlus,self.StuffPlus,self.LocationPlus,self.SituationPlus,self.Vel,self.BreakHoriz,self.BreakVert)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_PitcherStuff]:
		items = cursor.execute("SELECT * FROM PitcherStuff " + conditional, values).fetchall()
		return [DB_PitcherStuff(i) for i in items]


##############################################################################################
class DB_PitcherStatcastMonth:
	__slots__ = ('MlbId','Year','Month','ModelId','IsValid','Stuff','Pitch','Actual','Smoothed','NumPitches','StuffFastball','PitchFastball','ActFastball','SmoothedFastball','NumFastballs','StuffBreaking','PitchBreaking','ActBreaking','SmoothedBreaking','NumBreaking','StuffChangeup','PitchChangeup','ActChangeup','SmoothedChangeup','NumChangeup')

	def __init__(self, values : tuple[any]):
		self.MlbId = values[0]
		self.Year = values[1]
		self.Month = values[2]
		self.ModelId = values[3]
		self.IsValid = values[4]
		self.Stuff = values[5]
		self.Pitch = values[6]
		self.Actual = values[7]
		self.Smoothed = values[8]
		self.NumPitches = values[9]
		self.StuffFastball = values[10]
		self.PitchFastball = values[11]
		self.ActFastball = values[12]
		self.SmoothedFastball = values[13]
		self.NumFastballs = values[14]
		self.StuffBreaking = values[15]
		self.PitchBreaking = values[16]
		self.ActBreaking = values[17]
		self.SmoothedBreaking = values[18]
		self.NumBreaking = values[19]
		self.StuffChangeup = values[20]
		self.PitchChangeup = values[21]
		self.ActChangeup = values[22]
		self.SmoothedChangeup = values[23]
		self.NumChangeup = values[24]

	NUM_ELEMENTS = 25

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.MlbId,self.Year,self.Month,self.ModelId,self.IsValid,self.Stuff,self.Pitch,self.Actual,self.Smoothed,self.NumPitches,self.StuffFastball,self.PitchFastball,self.ActFastball,self.SmoothedFastball,self.NumFastballs,self.StuffBreaking,self.PitchBreaking,self.ActBreaking,self.SmoothedBreaking,self.NumBreaking,self.StuffChangeup,self.PitchChangeup,self.ActChangeup,self.SmoothedChangeup,self.NumChangeup)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_PitcherStatcastMonth]:
		items = cursor.execute("SELECT * FROM PitcherStatcastMonth " + conditional, values).fetchall()
		return [DB_PitcherStatcastMonth(i) for i in items]


##############################################################################################
class DB_PitchValue:
	__slots__ = ('ModelId','GameId','PitchId','PitcherId','StuffPlus','StuffRuns','PitchPlus','PitchRuns')

	def __init__(self, values : tuple[any]):
		self.ModelId = values[0]
		self.GameId = values[1]
		self.PitchId = values[2]
		self.PitcherId = values[3]
		self.StuffPlus = values[4]
		self.StuffRuns = values[5]
		self.PitchPlus = values[6]
		self.PitchRuns = values[7]

	NUM_ELEMENTS = 8

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.ModelId,self.GameId,self.PitchId,self.PitcherId,self.StuffPlus,self.StuffRuns,self.PitchPlus,self.PitchRuns)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_PitchValue]:
		items = cursor.execute("SELECT * FROM PitchValue " + conditional, values).fetchall()
		return [DB_PitchValue(i) for i in items]


##############################################################################################
class DB_PitchModelResultBasis:
	__slots__ = ('Year','ModelId','CountBalls','CountStrikes','OutputType','Min','Perc5','Avg','Median','Perc95','Max')

	def __init__(self, values : tuple[any]):
		self.Year = values[0]
		self.ModelId = values[1]
		self.CountBalls = values[2]
		self.CountStrikes = values[3]
		self.OutputType = values[4]
		self.Min = values[5]
		self.Perc5 = values[6]
		self.Avg = values[7]
		self.Median = values[8]
		self.Perc95 = values[9]
		self.Max = values[10]

	NUM_ELEMENTS = 11

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.Year,self.ModelId,self.CountBalls,self.CountStrikes,self.OutputType,self.Min,self.Perc5,self.Avg,self.Median,self.Perc95,self.Max)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_PitchModelResultBasis]:
		items = cursor.execute("SELECT * FROM PitchModelResultBasis " + conditional, values).fetchall()
		return [DB_PitchModelResultBasis(i) for i in items]


##############################################################################################
class DB_SituationValues:
	__slots__ = ('ModelId','Year','PitchClass','IsSameHand','Balls','Strikes','NumPitches','NumStuffPitches','LocMean','StuffMean','SitRuns','BiasRuns','ModelSd','ModelRuns','ActualRuns')

	def __init__(self, values : tuple[any]):
		self.ModelId = values[0]
		self.Year = values[1]
		self.PitchClass = values[2]
		self.IsSameHand = values[3]
		self.Balls = values[4]
		self.Strikes = values[5]
		self.NumPitches = values[6]
		self.NumStuffPitches = values[7]
		self.LocMean = values[8]
		self.StuffMean = values[9]
		self.SitRuns = values[10]
		self.BiasRuns = values[11]
		self.ModelSd = values[12]
		self.ModelRuns = values[13]
		self.ActualRuns = values[14]

	NUM_ELEMENTS = 15

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.ModelId,self.Year,self.PitchClass,self.IsSameHand,self.Balls,self.Strikes,self.NumPitches,self.NumStuffPitches,self.LocMean,self.StuffMean,self.SitRuns,self.BiasRuns,self.ModelSd,self.ModelRuns,self.ActualRuns)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_SituationValues]:
		items = cursor.execute("SELECT * FROM SituationValues " + conditional, values).fetchall()
		return [DB_SituationValues(i) for i in items]


##############################################################################################
