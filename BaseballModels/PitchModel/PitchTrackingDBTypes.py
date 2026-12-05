from __future__ import annotations
import sqlite3

class DB_PitchFlightpath:
	__slots__ = ('GameId','PitchId','Year','PitcherId','PitchType','PitchClass','PitIsR','BreakHoriz_05','BreakVer_05','BreakHoriz_10','BreakVer_10','BreakHoriz_15','BreakVer_15','BreakHoriz_20','BreakVer_20','BreakHoriz_25','BreakVer_25','HAA','VAA','HB','IVB','VB','Vel','TrackingError','PlateX','PlateZ')

	def __init__(self, values : tuple[any]):
		self.GameId = values[0]
		self.PitchId = values[1]
		self.Year = values[2]
		self.PitcherId = values[3]
		self.PitchType = values[4]
		self.PitchClass = values[5]
		self.PitIsR = values[6]
		self.BreakHoriz_05 = values[7]
		self.BreakVer_05 = values[8]
		self.BreakHoriz_10 = values[9]
		self.BreakVer_10 = values[10]
		self.BreakHoriz_15 = values[11]
		self.BreakVer_15 = values[12]
		self.BreakHoriz_20 = values[13]
		self.BreakVer_20 = values[14]
		self.BreakHoriz_25 = values[15]
		self.BreakVer_25 = values[16]
		self.HAA = values[17]
		self.VAA = values[18]
		self.HB = values[19]
		self.IVB = values[20]
		self.VB = values[21]
		self.Vel = values[22]
		self.TrackingError = values[23]
		self.PlateX = values[24]
		self.PlateZ = values[25]

	NUM_ELEMENTS = 26

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.GameId,self.PitchId,self.Year,self.PitcherId,self.PitchType,self.PitchClass,self.PitIsR,self.BreakHoriz_05,self.BreakVer_05,self.BreakHoriz_10,self.BreakVer_10,self.BreakHoriz_15,self.BreakVer_15,self.BreakHoriz_20,self.BreakVer_20,self.BreakHoriz_25,self.BreakVer_25,self.HAA,self.VAA,self.HB,self.IVB,self.VB,self.Vel,self.TrackingError,self.PlateX,self.PlateZ)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_PitchFlightpath]:
		items = cursor.execute("SELECT * FROM PitchFlightpath " + conditional, values).fetchall()
		return [DB_PitchFlightpath(i) for i in items]


##############################################################################################
class DB_PitchFlightpathGameDelta:
	__slots__ = ('GameId','PitchId','PitcherId','FastballPitchType','BreakHoriz_05Delta','BreakVer_05Delta','BreakHoriz_10Delta','BreakVer_10Delta','BreakHoriz_15Delta','BreakVer_15Delta','BreakHoriz_20Delta','BreakVer_20Delta','BreakHoriz_25Delta','BreakVer_25Delta','BreakHoriz_Delta','BreakVert_Delta','BreakIVB_Delta','Vel_Delta')

	def __init__(self, values : tuple[any]):
		self.GameId = values[0]
		self.PitchId = values[1]
		self.PitcherId = values[2]
		self.FastballPitchType = values[3]
		self.BreakHoriz_05Delta = values[4]
		self.BreakVer_05Delta = values[5]
		self.BreakHoriz_10Delta = values[6]
		self.BreakVer_10Delta = values[7]
		self.BreakHoriz_15Delta = values[8]
		self.BreakVer_15Delta = values[9]
		self.BreakHoriz_20Delta = values[10]
		self.BreakVer_20Delta = values[11]
		self.BreakHoriz_25Delta = values[12]
		self.BreakVer_25Delta = values[13]
		self.BreakHoriz_Delta = values[14]
		self.BreakVert_Delta = values[15]
		self.BreakIVB_Delta = values[16]
		self.Vel_Delta = values[17]

	NUM_ELEMENTS = 18

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.GameId,self.PitchId,self.PitcherId,self.FastballPitchType,self.BreakHoriz_05Delta,self.BreakVer_05Delta,self.BreakHoriz_10Delta,self.BreakVer_10Delta,self.BreakHoriz_15Delta,self.BreakVer_15Delta,self.BreakHoriz_20Delta,self.BreakVer_20Delta,self.BreakHoriz_25Delta,self.BreakVer_25Delta,self.BreakHoriz_Delta,self.BreakVert_Delta,self.BreakIVB_Delta,self.Vel_Delta)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_PitchFlightpathGameDelta]:
		items = cursor.execute("SELECT * FROM PitchFlightpathGameDelta " + conditional, values).fetchall()
		return [DB_PitchFlightpathGameDelta(i) for i in items]


##############################################################################################
class DB_PitchZoneNonCompetitive:
	__slots__ = ('Year','PitchClass','PitIsR','HitIsR','CountBalls','CountStrikes','PitchCount','ExpectedValueHitter')

	def __init__(self, values : tuple[any]):
		self.Year = values[0]
		self.PitchClass = values[1]
		self.PitIsR = values[2]
		self.HitIsR = values[3]
		self.CountBalls = values[4]
		self.CountStrikes = values[5]
		self.PitchCount = values[6]
		self.ExpectedValueHitter = values[7]

	NUM_ELEMENTS = 8

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.Year,self.PitchClass,self.PitIsR,self.HitIsR,self.CountBalls,self.CountStrikes,self.PitchCount,self.ExpectedValueHitter)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_PitchZoneNonCompetitive]:
		items = cursor.execute("SELECT * FROM PitchZoneNonCompetitive " + conditional, values).fetchall()
		return [DB_PitchZoneNonCompetitive(i) for i in items]


##############################################################################################
class DB_PitchZoneCompetitive:
	__slots__ = ('year','pitchClass','pitIsR','hitIsR','countBalls','countStrikes','zoneRow','zoneCol','pitchCount','swingCount','isCompetitive','hasEnoughSample','expectedValueHitter')

	def __init__(self, values : tuple[any]):
		self.year = values[0]
		self.pitchClass = values[1]
		self.pitIsR = values[2]
		self.hitIsR = values[3]
		self.countBalls = values[4]
		self.countStrikes = values[5]
		self.zoneRow = values[6]
		self.zoneCol = values[7]
		self.pitchCount = values[8]
		self.swingCount = values[9]
		self.isCompetitive = values[10]
		self.hasEnoughSample = values[11]
		self.expectedValueHitter = values[12]

	NUM_ELEMENTS = 13

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.year,self.pitchClass,self.pitIsR,self.hitIsR,self.countBalls,self.countStrikes,self.zoneRow,self.zoneCol,self.pitchCount,self.swingCount,self.isCompetitive,self.hasEnoughSample,self.expectedValueHitter)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_PitchZoneCompetitive]:
		items = cursor.execute("SELECT * FROM PitchZoneCompetitive " + conditional, values).fetchall()
		return [DB_PitchZoneCompetitive(i) for i in items]


##############################################################################################
class DB_PitchData:
	__slots__ = ('GameId','PitchId','Year','LevelId','Month','RunValueSmoothedHitter','RunValueHitter','Scenario','PitcherId','PitchType','PitchClass','CountBalls','CountStrike','PitIsR','HitIsR','ISO','WRC','HitterPa','Result','HadSwing','HadContact','IsInPlay','RunValueInPlay','IsWildPitchOpportunity','IsWildPitch','Vel','Extension','BreakInduced','BreakHorizontal','SpinRate','SpinAxis','ActiveSpin','Vaa','Haa','VaaAboveAverage','HaaAboveAverage','PlateX','PlateZ','ZoneTop','ZoneBot')

	def __init__(self, values : tuple[any]):
		self.GameId = values[0]
		self.PitchId = values[1]
		self.Year = values[2]
		self.LevelId = values[3]
		self.Month = values[4]
		self.RunValueSmoothedHitter = values[5]
		self.RunValueHitter = values[6]
		self.Scenario = values[7]
		self.PitcherId = values[8]
		self.PitchType = values[9]
		self.PitchClass = values[10]
		self.CountBalls = values[11]
		self.CountStrike = values[12]
		self.PitIsR = values[13]
		self.HitIsR = values[14]
		self.ISO = values[15]
		self.WRC = values[16]
		self.HitterPa = values[17]
		self.Result = values[18]
		self.HadSwing = values[19]
		self.HadContact = values[20]
		self.IsInPlay = values[21]
		self.RunValueInPlay = values[22]
		self.IsWildPitchOpportunity = values[23]
		self.IsWildPitch = values[24]
		self.Vel = values[25]
		self.Extension = values[26]
		self.BreakInduced = values[27]
		self.BreakHorizontal = values[28]
		self.SpinRate = values[29]
		self.SpinAxis = values[30]
		self.ActiveSpin = values[31]
		self.Vaa = values[32]
		self.Haa = values[33]
		self.VaaAboveAverage = values[34]
		self.HaaAboveAverage = values[35]
		self.PlateX = values[36]
		self.PlateZ = values[37]
		self.ZoneTop = values[38]
		self.ZoneBot = values[39]

	NUM_ELEMENTS = 40

                            
	def To_Tuple(self) -> tuple[any]:
		return (self.GameId,self.PitchId,self.Year,self.LevelId,self.Month,self.RunValueSmoothedHitter,self.RunValueHitter,self.Scenario,self.PitcherId,self.PitchType,self.PitchClass,self.CountBalls,self.CountStrike,self.PitIsR,self.HitIsR,self.ISO,self.WRC,self.HitterPa,self.Result,self.HadSwing,self.HadContact,self.IsInPlay,self.RunValueInPlay,self.IsWildPitchOpportunity,self.IsWildPitch,self.Vel,self.Extension,self.BreakInduced,self.BreakHorizontal,self.SpinRate,self.SpinAxis,self.ActiveSpin,self.Vaa,self.Haa,self.VaaAboveAverage,self.HaaAboveAverage,self.PlateX,self.PlateZ,self.ZoneTop,self.ZoneBot)
                        
	@staticmethod
	def Select_From_DB(cursor : 'sqlite3.Cursor', conditional: str, values: tuple) -> list[DB_PitchData]:
		items = cursor.execute("SELECT * FROM PitchData " + conditional, values).fetchall()
		return [DB_PitchData(i) for i in items]


##############################################################################################
