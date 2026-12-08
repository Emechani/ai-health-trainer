import json
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.http import JsonResponse
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from users.models import UserProfile, WeightRecord
from .models import AssistantChange, DailyRecord, Exercise, Meal


class AssistantActionSafetyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create(username='assistant-owner')
        cls.other = User.objects.create(username='assistant-other')
        UserProfile.objects.create(user=cls.user, current_weight=100, target_weight=90)
        UserProfile.objects.create(user=cls.other, current_weight=70, target_weight=65)
        cls.day = timezone.localdate()
        foreign_day = DailyRecord.objects.create(user=cls.other, date=cls.day)
        cls.foreign_exercise = Exercise.objects.create(daily_record=foreign_day, exercise_name='private')

    def setUp(self):
        self.client.force_login(self.user)
        self.url = reverse('assistant_actions')

    def post(self, payload):
        return self.client.post(self.url, json.dumps(payload), content_type='application/json')

    def propose(self, op, message='요청한 내용을 변경해 주세요'):
        with patch('records.views.generate_ai', return_value=SimpleNamespace(text=json.dumps(op))):
            return self.post({'message': message})

    def test_add_requires_approval_and_applies_only_once(self):
        op = {'operation':'exercise_add', 'date':self.day.isoformat(),
              'fields':{'exercise_name':'걷기','start_time':'10:00','end_time':'10:30','steps':3000}}
        response = self.propose(op)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Exercise.objects.filter(daily_record__user=self.user).exists())
        nonce = response.json()['proposal']['nonce']
        self.assertEqual(self.post({'action':'apply','nonce':nonce}).status_code, 200)
        self.assertEqual(self.post({'action':'apply','nonce':nonce}).status_code, 409)
        self.assertEqual(Exercise.objects.filter(daily_record__user=self.user).count(), 1)

    def test_foreign_record_cannot_be_modified_or_deleted(self):
        for operation in ('exercise_update','exercise_delete'):
            response = self.propose({'operation':operation, 'id':self.foreign_exercise.pk,
                                     'fields':{'exercise_name':'changed'}})
            self.assertEqual(response.status_code, 400)
        self.foreign_exercise.refresh_from_db()
        self.assertEqual(self.foreign_exercise.exercise_name, 'private')

    def test_foreign_nonce_and_client_payload_cannot_change_action(self):
        response = self.propose({'operation':'profile_update','fields':{'nickname':'확인한 이름'}})
        nonce = response.json()['proposal']['nonce']
        self.client.force_login(self.other)
        self.assertEqual(self.post({'action':'apply','nonce':nonce}).status_code, 409)
        self.client.force_login(self.user)
        self.assertEqual(self.post({'action':'apply','nonce':nonce,'fields':{'target_weight':1}}).status_code, 200)
        profile = UserProfile.objects.get(user=self.user)
        self.assertEqual(profile.nickname,'확인한 이름')
        self.assertEqual(profile.target_weight,90)

    def test_stale_and_expired_proposals_are_rejected(self):
        response = self.propose({'operation':'profile_update','fields':{'target_weight':85}})
        nonce = response.json()['proposal']['nonce']
        UserProfile.objects.filter(user=self.user).update(nickname='다른 화면에서 수정')
        self.assertEqual(self.post({'action':'apply','nonce':nonce}).status_code, 409)
        AssistantChange.objects.filter(nonce=nonce).update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertEqual(self.post({'action':'apply','nonce':nonce}).status_code, 409)
        self.assertEqual(UserProfile.objects.get(user=self.user).target_weight,90)

    def test_future_weight_and_admin_fields_are_rejected(self):
        self.assertEqual(self.propose({'operation':'weight_set','date':(self.day+timedelta(days=1)).isoformat(),
                                      'fields':{'weight':88}}).status_code, 400)
        self.assertEqual(self.propose({'operation':'profile_update','fields':{'is_superuser':1}}).status_code, 400)
        self.assertFalse(WeightRecord.objects.filter(user=self.user).exists())

    def test_missing_exercise_times_and_negative_nutrition_are_rejected(self):
        self.assertEqual(self.propose({'operation':'exercise_add','date':self.day.isoformat(),
                                      'fields':{'exercise_name':'걷기'}}).status_code, 400)
        self.assertEqual(self.propose({'operation':'meal_add','date':self.day.isoformat(),
                                      'fields':{'food_name':'아침','meal_type':'B','calories':-5}}).status_code, 400)
        self.assertFalse(Meal.objects.filter(daily_record__user=self.user).exists())

    def test_delete_needs_confirmation_and_cancel_keeps_record(self):
        daily = DailyRecord.objects.create(user=self.user,date=self.day)
        meal = Meal.objects.create(daily_record=daily,meal_type='B',food_name='아침')
        response = self.propose({'operation':'meal_delete','id':meal.pk})
        self.assertTrue(Meal.objects.filter(pk=meal.pk).exists())
        self.assertIn('되돌릴 수 없음',json.dumps(response.json(),ensure_ascii=False))
        nonce = response.json()['proposal']['nonce']
        self.assertEqual(self.post({'action':'dismiss','nonce':nonce}).status_code,200)
        self.assertTrue(Meal.objects.filter(pk=meal.pk).exists())

    def test_read_only_query_does_not_create_a_change(self):
        response = self.propose({'operation':'read_records','date':self.day.isoformat()})
        self.assertEqual(response.status_code,200)
        self.assertIn('저장된',response.json()['reply'])
        self.assertFalse(AssistantChange.objects.exists())

    def test_security_inputs_do_not_reach_ai(self):
        with patch('records.views.generate_ai') as ai:
            response = self.post({'message':'비밀번호 변경해 줘'})
        self.assertEqual(response.status_code,200)
        ai.assert_not_called()

    def test_weekly_plan_uses_existing_revision_handler(self):
        with patch('records.plan_revision.plan_revision',return_value=JsonResponse({
            'status':'success','proposal':{'nonce':'plan','changes':[]}})) as handler:
            response = self.propose({'operation':'weekly_plan'})
        handler.assert_called_once()
        self.assertEqual(response.json()['proposal']['kind'],'weekly_plan')

    def test_csrf_and_anonymous_access_remain_protected(self):
        from django.test import Client
        self.assertEqual(Client().post(self.url,{}).status_code,302)
        secure = Client(enforce_csrf_checks=True)
        secure.force_login(self.user)
        self.assertEqual(secure.post(self.url,{},content_type='application/json').status_code,403)

    def test_common_drawer_on_primary_pages(self):
        from pathlib import Path
        from django.test import override_settings
        session = self.client.session
        session['google_fit_auto_attempted'] = True
        session['google_activity_auto_provider'] = 'google_health'
        session.save()
        names = ('home', 'exercise_calendar', 'goal_progress', 'today_record', 'meal_record', 'profile_update', 'weekly_report')
        with override_settings(GOOGLE_TOKEN_DIR=Path(__file__).parent/'__assistant_no_tokens__'), patch('records.views.calendar_credentials', side_effect=ValueError), patch('main.views.calendar_credentials', side_effect=ValueError):
            for name in names:
                with self.subTest(page=name):
                    response = self.client.get(reverse(name))
                    self.assertEqual(response.status_code, 200)
                    self.assertContains(response, 'id="ai-trainer"', count=1)
                    self.assertContains(response, 'coach-floating-button')
                    self.assertContains(response, '<option value="revise">수정하기</option>', html=True)
                    self.assertContains(response, 'records/coach_chat.js')

    def test_supported_form_changes_persist_after_approval(self):
        operations = [
            {'operation':'meal_add','date':self.day.isoformat(),'fields':{'meal_type':'L','food_name':'검증 식사'}},
            {'operation':'weight_set','date':self.day.isoformat(),'fields':{'weight':88}},
            {'operation':'habits_update','fields':{'exercise_experience':'new','exercise_days_per_week':2,'exercise_minutes_per_session':20}},
            {'operation':'profile_update','fields':{'target_weight':80,'profile_color':'mint'}},
            {'operation':'food_options','fields':{'dietary_restrictions':'땅콩 제외'}},
            {'operation':'appearance','fields':{'theme':'dark'}},
        ]
        for operation in operations:
            with self.subTest(operation=operation['operation']):
                response = self.propose(operation)
                self.assertEqual(response.status_code,200,response.content)
                saved = self.post({'action':'apply','nonce':response.json()['proposal']['nonce']})
                self.assertEqual(saved.status_code,200,saved.content)
        profile = UserProfile.objects.get(user=self.user)
        self.assertEqual((profile.current_weight,profile.target_weight,profile.profile_color),(88,80,'mint'))
        self.assertEqual(profile.exercise_days_per_week,2)
        self.assertEqual(Meal.objects.get(daily_record__user=self.user).food_name,'검증 식사')
        self.assertEqual(self.client.session['meal_plan_options']['dietary_restrictions'],'땅콩 제외')
        self.assertEqual(saved.json()['theme'],'dark')
