from odoo import fields, models, api, _


class Project(models.Model):
    _inherit = 'project.project'

    project_team_id = fields.Many2one('project.team', string='Project Team')


    def action_view_milestone(self):
        action = self.with_context(active_id=self.id, active_ids=self.ids) \
            .env.ref('kg_project_milestone.milestone_menu_action') \
            .sudo().read()[0]
        action['domain'] = [('project_id', '=', self.id)]
        return action



    def view_project_update(self):
        return {
            'name': _('Project Update'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'view_type': 'form',
            'res_model': 'project.update.wizard',
            'views': [(self.env.ref('kg_project_milestone.view_project_update_form').id, 'form')],
            'view_id': self.env.ref('kg_project_milestone.view_project_update_form').id,
            'target': 'new'
        }

    elapsed_percentage = fields.Float(compute='_compute_elapsed_percentage', store=True)
    project_type = fields.Selection([('engagement_model', 'Engagement Model'),
                                         ('development_project', 'Development Project')] ,string="Project Type")

    # @api.depends('date_start', 'date')
    # def _compute_elapsed_percentage(self):
    #     for project in self:
    #         if project.date_start and project.date:
    #             # Convert date fields to date objects
    #             date_start = fields.Date.from_string(project.date_start)
    #             date_end = fields.Date.from_string(project.date)
    #             today = fields.Date.context_today(self)
    #
    #             # Calculate total duration and elapsed days
    #             total_duration = (date_end - date_start).days
    #             days_elapsed = (today - date_start).days
    #             days_left = (date_end - today).days
    #
    #             # Calculate percentage of days left
    #             if total_duration > 0:
    #                 if days_left <= 0:
    #                     percentage_days_left = 100
    #                 else:
    #                     percentage_days_left = (days_left / total_duration) * 100
    #             else:
    #                 percentage_days_left = 0
    #
    #             # Ensure percentage is between 0 and 100
    #             elapsed_percentage = max(0, min(percentage_days_left, 100))
    #             project.elapsed_percentage =elapsed_percentage
    #
    #             print(f"Total Duration: {total_duration} days")
    #             print(f"Days Left: {days_left} days")
    #             print(f"Percentage of Days Left: {percentage_days_left:.2f}%")
    #             print(elapsed_percentage,'elapsed_percentage')
    #         # self.elapsed_percentage = elapsed_percentage

    @api.depends('date_start', 'date', 'milestone_ids.is_reached', 'project_type')
    def _compute_elapsed_percentage(self):
        for project in self:
            if project.project_type == 'engagement_model':
                if project.date_start and project.date:
                    # Convert date fields to date objects
                    date_start = fields.Date.from_string(project.date_start)
                    date_end = fields.Date.from_string(project.date)
                    today = fields.Date.context_today(self)

                    # Calculate total duration and elapsed days
                    total_duration = (date_end - date_start).days
                    days_left = (date_end - today).days

                    # Calculate percentage of days left
                    if total_duration > 0:
                        if days_left <= 0:
                            percentage_days_left = 100
                        else:
                            percentage_days_left = (days_left / total_duration) * 100
                    else:
                        percentage_days_left = 0

                    # Ensure percentage is between 0 and 100
                    elapsed_percentage = max(0, min(percentage_days_left, 100))
                    project.elapsed_percentage = elapsed_percentage

                    # Debug information
                    print(f"Total Duration: {total_duration} days")
                    print(f"Days Left: {days_left} days")
                    print(f"Percentage of Days Left: {percentage_days_left:.2f}%")
                    print(elapsed_percentage, 'elapsed_percentage')

            elif project.project_type == 'development_project':
                milestones = project.milestone_ids
                if milestones:
                    total_milestones = len(milestones)
                    completed_milestones = sum(milestone.is_reached for milestone in milestones)
                    if total_milestones > 0:
                        elapsed_percentage = (completed_milestones / total_milestones) * 100
                    else:
                        elapsed_percentage = 0
                else:
                    elapsed_percentage = 0

                project.elapsed_percentage = elapsed_percentage

                # Debug information
                print(f"Total Milestones: {total_milestones if milestones else 0}")
                print(f"Completed Milestones: {completed_milestones if milestones else 0}")
                print(f"Elapsed Percentage: {elapsed_percentage:.2f}%")




class TaskStage(models.Model):
    _inherit = 'project.task.type'

    company_id = fields.Many2one('res.company', string='Company', required=True,
                                 default=lambda self: self.env.company)
