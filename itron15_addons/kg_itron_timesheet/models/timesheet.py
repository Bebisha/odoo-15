# -*- coding: utf-8 -*-

from odoo import models, fields, api
import datetime 
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError


class Kg_Timesheet(models.Model):
	_inherit = 'account.analytic.line'

	date_start = fields.Datetime()
	date_end = fields.Datetime()
	# test = fields.Float()

	@api.onchange('date_start','date_end','project_id')
	def get_hourse_minute(self):
		if self.date_start and self.date_end:
			# now = fields.Datetime.from_string(fields.Datetime.now())
			# duration = relativedelta(now, now)
			# start_date = fields.Datetime.from_string(self.date_start)
			# end_date = fields.Datetime.from_string(self.date_end)
			delta = self.date_end - self.date_start
			if  self.date_end< self.date_start:
				raise ValidationError('Start time should be less than end time.')
			self.unit_amount = delta.total_seconds() / 3600.0




			# dif_tot = relativedelta(end_date, start_date)
			# print("dif_tot------->>",dif_tot)
			# duration = duration + dif_tot
			# print("duration------->>",duration)
			# dif_minut = (duration.days * 24* 60) +(duration.hours * 60) + (duration.minutes)
			# total_hr = (dif_minut / 60) + (dif_minut % 60) / float(100)
			# if dif_minut<0 or total_hr<0:
			# 	raise ValidationError('Start time should be less than end time.')
			# # total = "%d.%d" % (total_hr, dif_minut)
			# print("dif_minut------------->>>%s",dif_minut)
			# print("total_hr------------->>>%s",total_hr)
			# # print("total----------------->>>",total)
			# # total = duration + float(total)
			# self.unit_amount = float(total_hr)
			# self.unit_amount = 6.0
			# time_diff_sec = (self.date_end-self.date_start).total_seconds()
			# time_diff_sec = time_diff_sec % (24 * 3600)
			# hour = time_diff_sec // 3600
			# time_diff_sec %= 3600
			# minutes = time_diff_sec // 60
			# now = fields.Datetime.from_string(fields.Datetime.now())
			# print("now--->>",now)
			# duration = relativedelta(now, now)
			# print("duration--->",duration)
			# print("hour-->",hour)
			# print("minutes--->",minutes)
			# total = "%d.%02d" % (hour, minutes)
			# self.unit_amount = float(total)
			# print(total)
			# print(self.unit_amount)