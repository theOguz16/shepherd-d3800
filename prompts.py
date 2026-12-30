def prompt(k,r):
 if k=='BLiMP':return '',[r['sentence_good'],r['sentence_bad']],0
 if k=='ARC-C':return 'Question: '+r['question']+'\nAnswer:',r['choices']['text'],r['choices']['label'].index(r['answerKey'])
 if k=='BoolQ':return r['passage']+'\nQuestion: '+r['question']+'?\nAnswer:',['no','yes'],int(r['answer'])
 if k=='Belebele':
  text='P: '+r['flores_passage']+'\nQ: '+r['question'].strip()
  opts=[r['mc_answer'+str(j)] for j in range(1,5)]
  y=int(r['correct_answer_num'])-1
 elif k=='MMLU':
  text='The following are multiple choice questions (with answers) about '+r['subject'].replace('_',' ')+'.\n\n'+r['question'].strip()
  opts=r['choices'];y=r['answer']
 elif k=='GSM8K':
  return 'Question: '+r['question']+'\nGive your final numerical answer after ####.\nAnswer:',[],r['answer'].rsplit('####',1)[1].strip()
 elif k=='MBPP':
  assert len(r['test_list'])==3
  return 'You are an expert Python programmer, and here is your task: '+r['text']+' Your code should pass these tests:\n\n'+'\n'.join(r['test_list'])+'\n[BEGIN]\n',[],None
 elif k=='HumanEval':return r['prompt'],[],None
 else:raise ValueError(k)
 assert len(opts)==4
 return text+'\n'+'\n'.join(c+': '+s for c,s in zip('ABCD',opts))+'\nAnswer:',list('ABCD'),y
